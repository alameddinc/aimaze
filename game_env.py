import gymnasium as gym
from gymnasium import spaces
import numpy as np
from game_core import GameCore

class CompetitiveGameEnv(gym.Env):
    def __init__(self, level=1, render_mode=None):
        super().__init__()
        self.render_mode = render_mode
        self.game = GameCore(level, render=render_mode == "human")
        
        # Action space: [left, right, jump] for each action
        self.action_space = spaces.Discrete(8)  # 2^3 combinations
        
        # Observation space: game state
        self.observation_space = spaces.Box(
            low=-1.0, high=1.0, shape=(16,), dtype=np.float32
        )
        
        self.current_level = level
        
    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        
        # Reset with random level selection
        if options and 'level' in options:
            level = options['level']
        else:
            # Randomly select from available levels
            level = np.random.randint(1, 7)
        
        # 50% chance to swap spawn positions for fairness
        swap_spawns = np.random.random() > 0.5
        
        self.game.reset(level, swap_spawns=swap_spawns)
        observation = self.game.get_state()
        
        return observation, {}
    
    def step(self, actions):
        """
        actions: tuple of (action1, action2) where each action is 0-7
        """
        if isinstance(actions, tuple):
            action1_idx, action2_idx = actions
        else:
            # For single agent training, use random for opponent
            action1_idx = actions
            action2_idx = np.random.randint(0, 8)
        
        # Convert action indices to boolean arrays
        action1 = self.decode_action(action1_idx)
        action2 = self.decode_action(action2_idx)
        
        # Step the game
        observation, rewards, done = self.game.step(action1, action2)
        
        # Get individual rewards
        reward1, reward2 = rewards
        
        info = {
            'player1_reward': reward1,
            'player2_reward': reward2,
            'winner': self.game.winner
        }
        
        return observation, reward1, done, False, info
    
    def decode_action(self, action_idx):
        """Convert action index to boolean array [left, right, jump]"""
        return [
            bool(action_idx & 1),  # left
            bool(action_idx & 2),  # right
            bool(action_idx & 4),  # jump
        ]
    
    def render(self):
        if self.render_mode == "human":
            self.game.render()

class MultiAgentGameEnv:
    """Wrapper for multi-agent training"""
    def __init__(self, level=1, render_mode=None):
        self.env = CompetitiveGameEnv(level, render_mode)
        self.action_space = self.env.action_space
        self.observation_space = self.env.observation_space
        
    def reset(self, seed=None, options=None):
        obs, info = self.env.reset(seed, options)
        # Return observations for both agents
        return {"player1": obs, "player2": obs}, info
    
    def step(self, actions):
        """
        actions: dict with 'player1' and 'player2' keys
        """
        action1 = actions.get("player1", 0)
        action2 = actions.get("player2", 0)
        
        obs, _, done, truncated, info = self.env.step((action1, action2))
        
        # Create rewards dict
        rewards = {
            "player1": info['player1_reward'],
            "player2": info['player2_reward']
        }
        
        # Create observations dict (both agents see the same state)
        observations = {"player1": obs, "player2": obs}
        
        # Create done dict
        dones = {"player1": done, "player2": done}
        
        return observations, rewards, dones, {"player1": truncated, "player2": truncated}, info
    
    def render(self):
        self.env.render()
    
    def close(self):
        pass