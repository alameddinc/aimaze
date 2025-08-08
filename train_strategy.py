import os
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.distributions import Categorical
from game_env import MultiAgentGameEnv
from train_ppo import PPOAgent, PPONetwork
import json
from datetime import datetime

class StrategyTeacher:
    """Belirli stratejileri öğreten fine-tuning sınıfı"""
    
    def __init__(self):
        self.env = MultiAgentGameEnv(level=1)
        
        # Mevcut modelleri yükle
        self.agent1 = PPOAgent(name="player1", lr=1e-4)  # Düşük LR for fine-tuning
        self.agent2 = PPOAgent(name="player2", lr=1e-4)
        
        # Load existing models
        if os.path.exists("models/agent1_latest.pth"):
            self.agent1.load("models/agent1_latest.pth")
            print("✓ Agent 1 model loaded")
        else:
            print("⚠ No existing model for Agent 1, starting fresh")
            
        if os.path.exists("models/agent2_latest.pth"):
            self.agent2.load("models/agent2_latest.pth")
            print("✓ Agent 2 model loaded")
        else:
            print("⚠ No existing model for Agent 2, starting fresh")
    
    def get_expert_action(self, state, player_num, strategy="rush"):
        """
        Expert stratejiler üretir
        
        Strategies:
        - rush: Direkt çıkışa koş
        - block: Rakibi engellemeye çalış
        - smart: Duruma göre karar ver
        """
        # State'ten pozisyonları çıkar
        p1_x = state[0] * 800  # Denormalize
        p1_y = state[1] * 600
        p2_x = state[5] * 800
        p2_y = state[6] * 600
        exit_x = state[10] * 800
        exit_y = state[11] * 600
        
        if player_num == 1:
            my_x, my_y = p1_x, p1_y
            opp_x, opp_y = p2_x, p2_y
            on_ground = state[4]
        else:
            my_x, my_y = p2_x, p2_y
            opp_x, opp_y = p1_x, p1_y
            on_ground = state[9]
        
        action = 0  # Default: do nothing
        
        if strategy == "rush":
            # Çıkışa doğru koş
            if exit_x > my_x + 10:
                action |= 2  # Sağa git
            elif exit_x < my_x - 10:
                action |= 1  # Sola git
            
            # Zıplama kararı
            if exit_y < my_y - 30 and on_ground:
                action |= 4  # Zıpla
            # Engel varsa zıpla
            elif abs(opp_x - my_x) < 40 and opp_y < my_y and on_ground:
                action |= 4
                
        elif strategy == "block":
            # Rakibi engelle
            target_x = (opp_x + exit_x) / 2  # Rakip ile çıkış arasına geç
            
            if target_x > my_x + 10:
                action |= 2  # Sağa
            elif target_x < my_x - 10:
                action |= 1  # Sola
            
            # Rakip yakınsa üstüne zıpla
            if abs(opp_x - my_x) < 50 and opp_y > my_y and on_ground:
                action |= 4
                
        elif strategy == "smart":
            # Akıllı strateji: Önde isen rush, geride isen block
            my_dist = np.sqrt((my_x - exit_x)**2 + (my_y - exit_y)**2)
            opp_dist = np.sqrt((opp_x - exit_x)**2 + (opp_y - exit_y)**2)
            
            if my_dist < opp_dist:
                # Öndesin, rush yap
                return self.get_expert_action(state, player_num, "rush")
            else:
                # Geridesin, engellemeye çalış
                return self.get_expert_action(state, player_num, "block")
        
        return action
    
    def train_with_strategy(self, strategy="smart", episodes=500):
        """Belirli bir stratejiyi öğret"""
        
        print(f"\n{'='*50}")
        print(f"Teaching {strategy.upper()} Strategy")
        print(f"{'='*50}")
        
        for episode in range(episodes):
            level = np.random.randint(1, 7)
            obs, _ = self.env.reset(options={'level': level})
            done = {"player1": False, "player2": False}
            
            episode_reward1 = 0
            episode_reward2 = 0
            expert_actions_used = 0
            steps = 0
            
            while not done["player1"] and steps < 500:
                obs1 = obs["player1"]
                obs2 = obs["player2"]
                
                # %50 şansla expert action kullan (demonstration)
                use_expert1 = np.random.random() < 0.5
                use_expert2 = np.random.random() < 0.5
                
                if use_expert1:
                    action1 = self.get_expert_action(obs1, 1, strategy)
                    expert_actions_used += 1
                    # Fake log_prob ve value for storage
                    state_tensor = torch.FloatTensor(obs1).unsqueeze(0)
                    with torch.no_grad():
                        probs, value = self.agent1.network.forward(state_tensor)
                        dist = Categorical(probs)
                        log_prob1 = dist.log_prob(torch.tensor(action1))
                        value1 = value.item()
                else:
                    action1, log_prob1, value1 = self.agent1.select_action(obs1)
                
                if use_expert2:
                    action2 = self.get_expert_action(obs2, 2, strategy)
                    expert_actions_used += 1
                    state_tensor = torch.FloatTensor(obs2).unsqueeze(0)
                    with torch.no_grad():
                        probs, value = self.agent2.network.forward(state_tensor)
                        dist = Categorical(probs)
                        log_prob2 = dist.log_prob(torch.tensor(action2))
                        value2 = value.item()
                else:
                    action2, log_prob2, value2 = self.agent2.select_action(obs2)
                
                # Step
                next_obs, rewards, done, _, info = self.env.step({
                    "player1": action1,
                    "player2": action2
                })
                
                # Bonus reward for using expert strategy
                if use_expert1:
                    rewards["player1"] += 0.5
                if use_expert2:
                    rewards["player2"] += 0.5
                
                # Store transitions
                self.agent1.store_transition(obs1, action1, log_prob1, 
                                           rewards["player1"], done["player1"], value1)
                self.agent2.store_transition(obs2, action2, log_prob2,
                                           rewards["player2"], done["player2"], value2)
                
                episode_reward1 += rewards["player1"]
                episode_reward2 += rewards["player2"]
                
                obs = next_obs
                steps += 1
            
            # Update every 32 episodes
            if (episode + 1) % 32 == 0:
                loss1 = self.agent1.update()
                loss2 = self.agent2.update()
                
                # Decay exploration
                self.agent1.epsilon = max(0.01, self.agent1.epsilon * 0.995)
                self.agent2.epsilon = max(0.01, self.agent2.epsilon * 0.995)
            
            # Print progress
            if (episode + 1) % 50 == 0:
                winner = "P1" if info.get('winner') == 1 else "P2" if info.get('winner') == 2 else "Draw"
                print(f"Episode {episode+1}/{episodes} | "
                      f"Level: {level} | Winner: {winner} | "
                      f"Expert actions: {expert_actions_used}/{steps*2} | "
                      f"Rewards: P1={episode_reward1:.1f}, P2={episode_reward2:.1f}")
        
        # Save fine-tuned models
        self.agent1.save(f"models/agent1_{strategy}.pth")
        self.agent2.save(f"models/agent2_{strategy}.pth")
        print(f"\n✓ {strategy.upper()} strategy training completed!")
        print(f"Models saved as agent1_{strategy}.pth and agent2_{strategy}.pth")
    
    def train_all_strategies(self):
        """Tüm stratejileri sırayla öğret"""
        
        strategies = [
            ("rush", 300),    # Hızlı çıkışa gitme
            ("block", 300),   # Engelleme
            ("smart", 400),   # Akıllı karar verme
        ]
        
        for strategy, episodes in strategies:
            self.train_with_strategy(strategy, episodes)
            
        # Final mixed training
        print("\n" + "="*50)
        print("FINAL MIXED STRATEGY TRAINING")
        print("="*50)
        
        for episode in range(500):
            # Her episode'da rastgele strateji seç
            strategy = np.random.choice(["rush", "block", "smart"])
            
            level = np.random.randint(1, 7)
            obs, _ = self.env.reset(options={'level': level})
            done = {"player1": False, "player2": False}
            
            while not done["player1"]:
                obs1 = obs["player1"]
                obs2 = obs["player2"]
                
                # Bazen expert, bazen kendi kararı
                if np.random.random() < 0.3:  # %30 expert
                    action1 = self.get_expert_action(obs1, 1, strategy)
                    action2 = self.get_expert_action(obs2, 2, strategy)
                    
                    # Get log probs for storage
                    state1 = torch.FloatTensor(obs1).unsqueeze(0)
                    state2 = torch.FloatTensor(obs2).unsqueeze(0)
                    with torch.no_grad():
                        probs1, value1 = self.agent1.network.forward(state1)
                        probs2, value2 = self.agent2.network.forward(state2)
                        log_prob1 = Categorical(probs1).log_prob(torch.tensor(action1))
                        log_prob2 = Categorical(probs2).log_prob(torch.tensor(action2))
                        value1 = value1.item()
                        value2 = value2.item()
                else:
                    action1, log_prob1, value1 = self.agent1.select_action(obs1)
                    action2, log_prob2, value2 = self.agent2.select_action(obs2)
                
                next_obs, rewards, done, _, info = self.env.step({
                    "player1": action1,
                    "player2": action2
                })
                
                self.agent1.store_transition(obs1, action1, log_prob1,
                                           rewards["player1"], done["player1"], value1)
                self.agent2.store_transition(obs2, action2, log_prob2,
                                           rewards["player2"], done["player2"], value2)
                
                obs = next_obs
            
            if (episode + 1) % 32 == 0:
                self.agent1.update()
                self.agent2.update()
            
            if (episode + 1) % 100 == 0:
                print(f"Mixed training episode {episode+1}/500")
        
        # Save final models
        self.agent1.save("models/agent1_final.pth")
        self.agent2.save("models/agent2_final.pth")
        print("\n✓ All strategies trained successfully!")
        print("Final models saved as agent1_final.pth and agent2_final.pth")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Fine-tune agents with specific strategies')
    parser.add_argument('--strategy', type=str, default='all',
                       choices=['rush', 'block', 'smart', 'all'],
                       help='Strategy to teach (default: all)')
    parser.add_argument('--episodes', type=int, default=500,
                       help='Number of episodes per strategy')
    
    args = parser.parse_args()
    
    teacher = StrategyTeacher()
    
    if args.strategy == 'all':
        teacher.train_all_strategies()
    else:
        teacher.train_with_strategy(args.strategy, args.episodes)
    
    print("\n" + "="*50)
    print("Fine-tuning completed!")
    print("Test the new models with:")
    print("  python play_game.py --mode ai")
    print("="*50)

if __name__ == "__main__":
    main()