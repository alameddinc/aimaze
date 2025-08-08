import pygame
import torch
import numpy as np
from game_env import MultiAgentGameEnv
from train_ppo import PPOAgent
import sys
import os

def play_trained_agents(level=1, model_path="models/", deterministic=False):
    """Watch trained agents play the game"""
    
    # Initialize Pygame
    pygame.init()
    
    # Create environment with rendering
    env = MultiAgentGameEnv(level=level, render_mode="human")
    
    # Load trained agents
    agent1 = PPOAgent(name="player1")
    agent2 = PPOAgent(name="player2")
    
    # Load the latest models
    model1_path = os.path.join(model_path, "agent1_latest.pth")
    model2_path = os.path.join(model_path, "agent2_latest.pth")
    
    if not agent1.load(model1_path):
        print(f"Warning: Could not load model from {model1_path}")
        print("Using untrained agent for Player 1")
    else:
        print(f"Loaded Player 1 model from {model1_path}")
    
    if not agent2.load(model2_path):
        print(f"Warning: Could not load model from {model2_path}")
        print("Using untrained agent for Player 2")
    else:
        print(f"Loaded Player 2 model from {model2_path}")
    
    # Game loop
    clock = pygame.time.Clock()
    running = True
    current_level = level
    
    print("\n" + "="*50)
    print("TRAINED AGENTS PLAYING")
    print("="*50)
    print("Controls:")
    print("  ESC - Quit")
    print("  R - Restart current level")
    print("  1-6 - Switch to level 1-6")
    print("  SPACE - Pause/Resume")
    print(f"Mode: {'Deterministic' if deterministic else 'Stochastic (varied behavior)'}")
    print("="*50)
    
    # Reset environment
    obs, _ = env.reset(options={'level': current_level})
    done = {"player1": False, "player2": False}
    paused = False
    episode_reward1 = 0
    episode_reward2 = 0
    steps = 0
    
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    # Restart current level
                    obs, _ = env.reset(options={'level': current_level})
                    done = {"player1": False, "player2": False}
                    episode_reward1 = 0
                    episode_reward2 = 0
                    steps = 0
                    print(f"\nRestarted Level {current_level}")
                elif event.key == pygame.K_SPACE:
                    paused = not paused
                    print("PAUSED" if paused else "RESUMED")
                elif pygame.K_1 <= event.key <= pygame.K_6:
                    # Switch level
                    current_level = event.key - pygame.K_0
                    obs, _ = env.reset(options={'level': current_level})
                    done = {"player1": False, "player2": False}
                    episode_reward1 = 0
                    episode_reward2 = 0
                    steps = 0
                    print(f"\nSwitched to Level {current_level}")
        
        if not paused and not done["player1"]:
            # Get observations
            obs1 = obs["player1"]
            obs2 = obs["player2"]
            
            # Get actions from trained agents
            with torch.no_grad():
                state1 = torch.FloatTensor(obs1).unsqueeze(0)
                state2 = torch.FloatTensor(obs2).unsqueeze(0)
                
                probs1, _ = agent1.network.forward(state1)
                probs2, _ = agent2.network.forward(state2)
                
                if deterministic:
                    # Deterministik: Her zaman en yüksek olasılıklı aksiyonu seç
                    action1 = torch.argmax(probs1).item()
                    action2 = torch.argmax(probs2).item()
                else:
                    # Stochastic: Olasılık dağılımından örnekle
                    dist1 = torch.distributions.Categorical(probs1)
                    dist2 = torch.distributions.Categorical(probs2)
                    
                    action1 = dist1.sample().item()
                    action2 = dist2.sample().item()
            
            # Step environment
            obs, rewards, done, _, info = env.step({"player1": action1, "player2": action2})
            
            episode_reward1 += rewards["player1"]
            episode_reward2 += rewards["player2"]
            steps += 1
            
            # Check if episode ended
            if done["player1"]:
                winner = "Player 1 (Blue)" if info.get('winner') == 1 else "Player 2 (Red)" if info.get('winner') == 2 else "No one"
                print(f"\n{'='*50}")
                print(f"Episode Finished!")
                print(f"Winner: {winner}")
                print(f"Steps: {steps}")
                print(f"Player 1 Total Reward: {episode_reward1:.2f}")
                print(f"Player 2 Total Reward: {episode_reward2:.2f}")
                print(f"{'='*50}")
                print("\nPress R to restart, 1-6 to change level, or ESC to quit")
        
        # Render
        env.render()
        clock.tick(30)  # 30 FPS for smoother visualization
    
    pygame.quit()

def play_manual_vs_ai(level=1, model_path="models/"):
    """Play manually against a trained AI"""
    
    # Initialize Pygame
    pygame.init()
    
    # Create environment with rendering
    env = MultiAgentGameEnv(level=level, render_mode="human")
    
    # Load trained agent for Player 2
    agent2 = PPOAgent(name="player2")
    model2_path = os.path.join(model_path, "agent2_latest.pth")
    
    if not agent2.load(model2_path):
        print(f"Warning: Could not load model from {model2_path}")
        print("Using untrained agent for AI")
    else:
        print(f"Loaded AI model from {model2_path}")
    
    # Game loop
    clock = pygame.time.Clock()
    running = True
    current_level = level
    
    print("\n" + "="*50)
    print("MANUAL VS AI MODE")
    print("="*50)
    print("You control Player 1 (Blue):")
    print("  A/D - Move left/right")
    print("  W - Jump")
    print("\nOther controls:")
    print("  ESC - Quit")
    print("  R - Restart current level")
    print("  1-6 - Switch to level 1-6")
    print("="*50)
    
    # Reset environment
    from game_core import GameCore
    game = GameCore(level=current_level, render=True)
    done = False
    
    while running:
        keys = pygame.key.get_pressed()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    game.reset(current_level)
                    done = False
                    print(f"\nRestarted Level {current_level}")
                elif pygame.K_1 <= event.key <= pygame.K_6:
                    current_level = event.key - pygame.K_0
                    game.reset(current_level)
                    done = False
                    print(f"\nSwitched to Level {current_level}")
        
        if not done:
            # Get manual input for Player 1
            action1 = [
                keys[pygame.K_a],  # left
                keys[pygame.K_d],  # right
                keys[pygame.K_w]   # jump
            ]
            
            # Get AI action for Player 2
            state = game.get_state()
            with torch.no_grad():
                state_tensor = torch.FloatTensor(state).unsqueeze(0)
                probs, _ = agent2.network.forward(state_tensor)
                action2_idx = torch.argmax(probs).item()
            
            # Decode AI action
            action2 = [
                bool(action2_idx & 1),  # left
                bool(action2_idx & 2),  # right
                bool(action2_idx & 4),  # jump
            ]
            
            # Step game
            _, _, done = game.step(action1, action2)
            
            if done:
                if game.winner == 1:
                    print("\n🎉 YOU WON! 🎉")
                elif game.winner == 2:
                    print("\n💀 AI WON! 💀")
                else:
                    print("\n⏱️ TIME'S UP! ⏱️")
                print("Press R to restart or ESC to quit")
        
        # Render
        game.render()
        clock.tick(60)
    
    pygame.quit()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Play the trained game')
    parser.add_argument('--mode', type=str, default='ai', choices=['ai', 'manual'],
                       help='Play mode: ai (watch AI vs AI) or manual (play vs AI)')
    parser.add_argument('--level', type=int, default=1, choices=range(1, 7),
                       help='Starting level (1-6)')
    parser.add_argument('--model-path', type=str, default='models/',
                       help='Path to the models directory')
    parser.add_argument('--deterministic', action='store_true',
                       help='Use deterministic actions (same behavior each time)')
    
    args = parser.parse_args()
    
    if args.mode == 'ai':
        play_trained_agents(level=args.level, model_path=args.model_path, deterministic=args.deterministic)
    else:
        play_manual_vs_ai(level=args.level, model_path=args.model_path)