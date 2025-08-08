import os
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.distributions import Categorical
from game_env import MultiAgentGameEnv
import json
from datetime import datetime
import gc  # Garbage collection için

class PPONetwork(nn.Module):
    def __init__(self, input_dim=16, hidden_dim=128, output_dim=8):
        super().__init__()
        
        self.actor = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, output_dim),
            nn.Softmax(dim=-1)
        )
        
        self.critic = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1)
        )
    
    def forward(self, state):
        return self.actor(state), self.critic(state)
    
    def get_action(self, state):
        probs, _ = self.forward(state)
        dist = Categorical(probs)
        action = dist.sample()
        log_prob = dist.log_prob(action)
        return action.item(), log_prob

class PPOAgent:
    def __init__(self, name="agent", lr=3e-4, gamma=0.99, eps_clip=0.2, k_epochs=4):
        self.name = name
        self.network = PPONetwork()
        self.optimizer = optim.Adam(self.network.parameters(), lr=lr)
        
        self.gamma = gamma
        self.eps_clip = eps_clip
        self.k_epochs = k_epochs
        self.epsilon = 0.5  # Exploration rate - 0.3'ten 0.5'e artırdık
        self.epsilon_decay = 0.999  # Daha yavaş azalsın
        self.epsilon_min = 0.05  # Minimum daha yüksek
        
        self.memory = {
            'states': [],
            'actions': [],
            'log_probs': [],
            'rewards': [],
            'dones': [],
            'values': []
        }
    
    def select_action(self, state):
        # Epsilon-greedy exploration
        if np.random.random() < self.epsilon:
            # Random action
            action = np.random.randint(0, 8)
            state_tensor = torch.FloatTensor(state).unsqueeze(0)
            with torch.no_grad():
                probs, value = self.network.forward(state_tensor)
                dist = Categorical(probs)
                log_prob = dist.log_prob(torch.tensor(action))
            return action, log_prob, value.item()
        else:
            # Policy action
            state_tensor = torch.FloatTensor(state).unsqueeze(0)
            
            with torch.no_grad():
                probs, value = self.network.forward(state_tensor)
            
            dist = Categorical(probs)
            action = dist.sample()
            log_prob = dist.log_prob(action)
            
            return action.item(), log_prob, value.item()
    
    def store_transition(self, state, action, log_prob, reward, done, value):
        self.memory['states'].append(state)
        self.memory['actions'].append(action)
        self.memory['log_probs'].append(log_prob)
        self.memory['rewards'].append(reward)
        self.memory['dones'].append(done)
        self.memory['values'].append(value)
    
    def compute_returns(self):
        returns = []
        discounted_reward = 0
        
        for reward, done in zip(reversed(self.memory['rewards']), reversed(self.memory['dones'])):
            if done:
                discounted_reward = 0
            discounted_reward = reward + self.gamma * discounted_reward
            returns.insert(0, discounted_reward)
        
        return torch.FloatTensor(returns)
    
    def update(self):
        if len(self.memory['states']) == 0:
            return 0
        
        # Convert to tensors
        old_states = torch.FloatTensor(np.array(self.memory['states']))
        old_actions = torch.LongTensor(self.memory['actions'])
        old_log_probs = torch.stack(self.memory['log_probs']).detach()
        
        # Compute returns and advantages
        returns = self.compute_returns()
        old_values = torch.FloatTensor(self.memory['values'])
        advantages = returns - old_values
        advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)
        
        total_loss = 0
        
        # PPO update
        for _ in range(self.k_epochs):
            # Get current predictions
            probs, values = self.network.forward(old_states)
            dist = Categorical(probs)
            
            new_log_probs = dist.log_prob(old_actions)
            entropy = dist.entropy()
            
            # Compute ratio
            ratio = torch.exp(new_log_probs - old_log_probs)
            
            # Compute surrogate losses
            surr1 = ratio * advantages
            surr2 = torch.clamp(ratio, 1 - self.eps_clip, 1 + self.eps_clip) * advantages
            
            # Compute losses
            actor_loss = -torch.min(surr1, surr2).mean()
            critic_loss = nn.MSELoss()(values.squeeze(), returns)
            entropy_loss = -0.01 * entropy.mean()
            
            loss = actor_loss + 0.5 * critic_loss + entropy_loss
            
            # Update network
            self.optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(self.network.parameters(), 0.5)
            self.optimizer.step()
            
            total_loss += loss.item()
        
        # Clear memory
        self.memory = {
            'states': [],
            'actions': [],
            'log_probs': [],
            'rewards': [],
            'dones': [],
            'values': []
        }
        
        return total_loss / self.k_epochs
    
    def save(self, path):
        torch.save({
            'network_state_dict': self.network.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
        }, path)
    
    def load(self, path):
        if os.path.exists(path):
            checkpoint = torch.load(path)
            self.network.load_state_dict(checkpoint['network_state_dict'])
            self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
            return True
        return False

def train():
    # Create environment
    env = MultiAgentGameEnv(level=1)
    
    # Create agents
    # Learning rate'i optimize edelim
    agent1 = PPOAgent(name="player1", lr=3e-4)  # Geri 3e-4'e çıkardık
    agent2 = PPOAgent(name="player2", lr=3e-4)
    
    # Training parameters
    num_episodes = 3000  # Test için azaltıldı (10000'den)
    update_interval = 32  # Daha sık güncelleme - bellek sorununu azaltır
    save_interval = 100
    
    # Create directories
    os.makedirs("models", exist_ok=True)
    os.makedirs("logs", exist_ok=True)
    
    # Load existing models if available
    agent1.load("models/agent1_latest.pth")
    agent2.load("models/agent2_latest.pth")
    
    # Training metrics
    episode_rewards = []
    win_counts = {"player1": 0, "player2": 0, "draw": 0}
    level_counts = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0}
    # Level bazında kazanma istatistikleri
    level_wins = {
        1: {"player1": 0, "player2": 0, "draw": 0},
        2: {"player1": 0, "player2": 0, "draw": 0},
        3: {"player1": 0, "player2": 0, "draw": 0},
        4: {"player1": 0, "player2": 0, "draw": 0},
        5: {"player1": 0, "player2": 0, "draw": 0},
        6: {"player1": 0, "player2": 0, "draw": 0}
    }
    
    print("Starting PPO training...")
    print("=" * 50)
    
    for episode in range(num_episodes):
        # Random level selection
        level = np.random.randint(1, 7)
        level_counts[level] += 1
        
        # %50 şansla oyuncuların pozisyonlarını değiştir (fairness için)
        swap_positions = np.random.random() > 0.5
        
        obs, _ = env.reset(options={'level': level})
        
        # Pozisyon değişimi yapılacaksa state'i güncelle
        if swap_positions:
            # Bu bir hack ama dengeleme için
            # Not: Daha temiz çözüm env içinde yapılabilir
            pass
        
        done = {"player1": False, "player2": False}
        episode_reward1 = 0
        episode_reward2 = 0
        steps = 0
        max_steps_per_episode = 500  # Episode başına maksimum adım sayısı
        
        while not done["player1"] and steps < max_steps_per_episode:
            # Get observations for both agents
            obs1 = obs["player1"]
            obs2 = obs["player2"]
            
            # Select actions
            action1, log_prob1, value1 = agent1.select_action(obs1)
            action2, log_prob2, value2 = agent2.select_action(obs2)
            
            # Step environment
            next_obs, rewards, done, _, info = env.step({"player1": action1, "player2": action2})
            
            # Store transitions
            agent1.store_transition(obs1, action1, log_prob1, rewards["player1"], done["player1"], value1)
            agent2.store_transition(obs2, action2, log_prob2, rewards["player2"], done["player2"], value2)
            
            episode_reward1 += rewards["player1"]
            episode_reward2 += rewards["player2"]
            
            obs = next_obs
            steps += 1
        
        # Track winner
        if info.get('winner') == 1:
            win_counts["player1"] += 1
            level_wins[level]["player1"] += 1
        elif info.get('winner') == 2:
            win_counts["player2"] += 1
            level_wins[level]["player2"] += 1
        else:
            win_counts["draw"] += 1
            level_wins[level]["draw"] += 1
        
        episode_rewards.append((episode_reward1, episode_reward2))
        
        # Update agents
        if (episode + 1) % update_interval == 0:
            try:
                loss1 = agent1.update()
                loss2 = agent2.update()
                
                # Decay epsilon
                agent1.epsilon = max(agent1.epsilon_min, agent1.epsilon * agent1.epsilon_decay)
                agent2.epsilon = max(agent2.epsilon_min, agent2.epsilon * agent2.epsilon_decay)
            except Exception as e:
                print(f"Update error: {e}")
                # Clear memory on error
                agent1.memory = {'states': [], 'actions': [], 'log_probs': [], 'rewards': [], 'dones': [], 'values': []}
                agent2.memory = {'states': [], 'actions': [], 'log_probs': [], 'rewards': [], 'dones': [], 'values': []}
        
        # Save models
        if (episode + 1) % save_interval == 0:
            agent1.save(f"models/agent1_ep{episode+1}.pth")
            agent2.save(f"models/agent2_ep{episode+1}.pth")
            agent1.save("models/agent1_latest.pth")
            agent2.save("models/agent2_latest.pth")
            
            # Calculate statistics
            recent_rewards = episode_rewards[-save_interval:]
            avg_reward1 = np.mean([r[0] for r in recent_rewards])
            avg_reward2 = np.mean([r[1] for r in recent_rewards])
            
            # Save logs
            log_data = {
                "episode": episode + 1,
                "avg_reward_p1": float(avg_reward1),
                "avg_reward_p2": float(avg_reward2),
                "win_rate_p1": win_counts["player1"] / save_interval,
                "win_rate_p2": win_counts["player2"] / save_interval,
                "draw_rate": win_counts["draw"] / save_interval,
                "timestamp": datetime.now().isoformat()
            }
            
            with open(f"logs/training_log_ep{episode+1}.json", 'w') as f:
                json.dump(log_data, f, indent=2)
            
            # Print progress
            print(f"\nEpisode {episode+1}/{num_episodes}")
            print(f"Avg Rewards - P1: {avg_reward1:.2f}, P2: {avg_reward2:.2f}")
            print(f"Overall Win Rates - P1: {win_counts['player1']}/{save_interval}, P2: {win_counts['player2']}/{save_interval}, Draw: {win_counts['draw']}/{save_interval}")
            print(f"\nLevel Statistics (last {save_interval} episodes):")
            for lvl in range(1, 7):
                total = level_counts[lvl]
                if total > 0:
                    p1_wins = level_wins[lvl]["player1"]
                    p2_wins = level_wins[lvl]["player2"]
                    draws = level_wins[lvl]["draw"]
                    print(f"  Level {lvl} ({total} games): P1={p1_wins}, P2={p2_wins}, Draw={draws}")
            print("-" * 50)
            
            # Reset win counts and level counts
            win_counts = {"player1": 0, "player2": 0, "draw": 0}
            level_counts = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0}
            level_wins = {
                1: {"player1": 0, "player2": 0, "draw": 0},
                2: {"player1": 0, "player2": 0, "draw": 0},
                3: {"player1": 0, "player2": 0, "draw": 0},
                4: {"player1": 0, "player2": 0, "draw": 0},
                5: {"player1": 0, "player2": 0, "draw": 0},
                6: {"player1": 0, "player2": 0, "draw": 0}
            }
            
            # Garbage collection - bellek temizliği
            gc.collect()
            torch.cuda.empty_cache() if torch.cuda.is_available() else None
    
    print("\nTraining completed!")
    print(f"Models saved in 'models/' directory")
    print(f"Logs saved in 'logs/' directory")

if __name__ == "__main__":
    train()