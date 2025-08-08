import pygame
import json
import numpy as np

class GameCore:
    def __init__(self, level_num=1, render=False):
        self.SCREEN_WIDTH = 800
        self.SCREEN_HEIGHT = 600
        self.GRAVITY = 0.5
        self.JUMP_STRENGTH = -12
        self.PLAYER_SIZE = 30
        self.GRID_SIZE = 20
        self.render_mode = render
        
        if self.render_mode:
            pygame.init()
            self.screen = pygame.display.set_mode((self.SCREEN_WIDTH, self.SCREEN_HEIGHT))
            self.clock = pygame.time.Clock()
        
        self.reset(level_num)
    
    def reset(self, level_num=None, swap_spawns=False):
        if level_num:
            self.current_level = level_num
        
        # Load level
        level_data = self.load_level(self.current_level)
        
        # Initialize platforms
        self.platforms = [pygame.Rect(*p) for p in level_data.get('platforms', [])]
        self.v_platforms = [pygame.Rect(*p) for p in level_data.get('v_platforms', [])]
        
        # Initialize players
        spawn1 = level_data.get('spawn1_pos', [100, 400])
        spawn2 = level_data.get('spawn2_pos', [200, 400])
        
        # Swap spawns for fairness (50% chance in training)
        if swap_spawns:
            spawn1, spawn2 = spawn2, spawn1
            
        self.exit_pos = level_data.get('exit_pos', [740, 540])
        
        self.player1 = {
            'rect': pygame.Rect(spawn1[0], spawn1[1], self.PLAYER_SIZE, self.PLAYER_SIZE),
            'vel_x': 0,
            'vel_y': 0,
            'on_ground': False
        }
        
        self.player2 = {
            'rect': pygame.Rect(spawn2[0], spawn2[1], self.PLAYER_SIZE, self.PLAYER_SIZE),
            'vel_x': 0,
            'vel_y': 0,
            'on_ground': False
        }
        
        self.winner = None
        self.steps = 0
        self.max_steps = 500  # 300 çok azdı, 500'e çıkaralım
        
    def load_level(self, level_num):
        try:
            with open(f'levels/level_{level_num}.json', 'r') as f:
                return json.load(f)
        except:
            # Default level if file not found
            return {
                'platforms': [],
                'v_platforms': [],
                'exit_pos': [740, 540],
                'spawn1_pos': [100, 400],
                'spawn2_pos': [200, 400]
            }
    
    def step(self, action1, action2):
        """
        Actions: [left, right, jump] for each player
        """
        self.steps += 1
        
        # Player 1 movement
        self.player1['vel_x'] = 0
        if action1[0]:  # left
            self.player1['vel_x'] = -4
        if action1[1]:  # right
            self.player1['vel_x'] = 4
        if action1[2] and self.player1['on_ground']:  # jump
            self.player1['vel_y'] = self.JUMP_STRENGTH
        
        # Player 2 movement  
        self.player2['vel_x'] = 0
        if action2[0]:  # left
            self.player2['vel_x'] = -4
        if action2[1]:  # right
            self.player2['vel_x'] = 4
        if action2[2] and self.player2['on_ground']:  # jump
            self.player2['vel_y'] = self.JUMP_STRENGTH
        
        # Apply physics for both players
        for player in [self.player1, self.player2]:
            # Gravity
            player['vel_y'] += self.GRAVITY
            if player['vel_y'] > 15:
                player['vel_y'] = 15
            
            # Apply horizontal movement with collision check
            old_x = player['rect'].x
            player['rect'].x += player['vel_x']
            
            # Check horizontal collisions
            for platform in self.platforms:
                if player['rect'].colliderect(platform):
                    if player['vel_x'] > 0:  # Moving right
                        player['rect'].right = platform.left
                    elif player['vel_x'] < 0:  # Moving left
                        player['rect'].left = platform.right
                    player['vel_x'] = 0
            
            # Check vertical platform (wall) collisions for horizontal movement
            for v_platform in self.v_platforms:
                if player['rect'].colliderect(v_platform):
                    if player['vel_x'] > 0:  # Moving right
                        player['rect'].right = v_platform.left
                    elif player['vel_x'] < 0:  # Moving left
                        player['rect'].left = v_platform.right
                    player['vel_x'] = 0
            
            # Apply vertical movement
            old_y = player['rect'].y
            player['rect'].y += player['vel_y']
            
            # Check vertical collisions with horizontal platforms
            player['on_ground'] = False
            for platform in self.platforms:
                if player['rect'].colliderect(platform):
                    if player['vel_y'] > 0:  # Falling
                        player['rect'].bottom = platform.top
                        player['vel_y'] = 0
                        player['on_ground'] = True
                    elif player['vel_y'] < 0:  # Jumping
                        player['rect'].top = platform.bottom
                        player['vel_y'] = 0
            
            # Check vertical collisions with vertical platforms
            for v_platform in self.v_platforms:
                if player['rect'].colliderect(v_platform):
                    # Check if player is on top of vertical platform
                    if player['vel_y'] > 0 and old_y + player['rect'].height <= v_platform.top:
                        player['rect'].bottom = v_platform.top
                        player['vel_y'] = 0
                        player['on_ground'] = True
                    elif player['vel_y'] < 0 and old_y >= v_platform.bottom:
                        player['rect'].top = v_platform.bottom
                        player['vel_y'] = 0
            
            # Screen boundaries
            if player['rect'].left < 0:
                player['rect'].left = 0
            if player['rect'].right > self.SCREEN_WIDTH:
                player['rect'].right = self.SCREEN_WIDTH
            if player['rect'].bottom > self.SCREEN_HEIGHT:
                player['rect'].bottom = self.SCREEN_HEIGHT
                player['vel_y'] = 0
                player['on_ground'] = True
        
        # Check if player stands on other player
        if self.player1['vel_y'] > 0:
            if (self.player1['rect'].bottom > self.player2['rect'].top and 
                self.player1['rect'].bottom < self.player2['rect'].top + 20 and
                self.player1['rect'].left < self.player2['rect'].right and
                self.player1['rect'].right > self.player2['rect'].left):
                self.player1['rect'].bottom = self.player2['rect'].top
                self.player1['vel_y'] = 0
                self.player1['on_ground'] = True
        
        if self.player2['vel_y'] > 0:
            if (self.player2['rect'].bottom > self.player1['rect'].top and 
                self.player2['rect'].bottom < self.player1['rect'].top + 20 and
                self.player2['rect'].left < self.player1['rect'].right and
                self.player2['rect'].right > self.player1['rect'].left):
                self.player2['rect'].bottom = self.player1['rect'].top
                self.player2['vel_y'] = 0
                self.player2['on_ground'] = True
        
        # Check winner
        exit_rect = pygame.Rect(self.exit_pos[0], self.exit_pos[1], self.GRID_SIZE*2, self.GRID_SIZE*2)
        if self.player1['rect'].colliderect(exit_rect):
            self.winner = 1
        elif self.player2['rect'].colliderect(exit_rect):
            self.winner = 2
        
        done = self.winner is not None or self.steps >= self.max_steps
        
        return self.get_state(), self.get_reward(), done
    
    def get_state(self):
        """Get normalized state for neural network"""
        state = np.array([
            # Player 1 position and velocity
            self.player1['rect'].x / self.SCREEN_WIDTH,
            self.player1['rect'].y / self.SCREEN_HEIGHT,
            self.player1['vel_x'] / 10,
            self.player1['vel_y'] / 20,
            int(self.player1['on_ground']),
            
            # Player 2 position and velocity
            self.player2['rect'].x / self.SCREEN_WIDTH,
            self.player2['rect'].y / self.SCREEN_HEIGHT,
            self.player2['vel_x'] / 10,
            self.player2['vel_y'] / 20,
            int(self.player2['on_ground']),
            
            # Exit position
            self.exit_pos[0] / self.SCREEN_WIDTH,
            self.exit_pos[1] / self.SCREEN_HEIGHT,
            
            # Relative positions
            (self.player1['rect'].x - self.player2['rect'].x) / self.SCREEN_WIDTH,
            (self.player1['rect'].y - self.player2['rect'].y) / self.SCREEN_HEIGHT,
            
            # Distance to exit for each player
            np.sqrt((self.player1['rect'].x - self.exit_pos[0])**2 + 
                   (self.player1['rect'].y - self.exit_pos[1])**2) / np.sqrt(self.SCREEN_WIDTH**2 + self.SCREEN_HEIGHT**2),
            np.sqrt((self.player2['rect'].x - self.exit_pos[0])**2 + 
                   (self.player2['rect'].y - self.exit_pos[1])**2) / np.sqrt(self.SCREEN_WIDTH**2 + self.SCREEN_HEIGHT**2),
        ], dtype=np.float32)
        
        return state
    
    def get_reward(self):
        """Calculate rewards for both players"""
        reward1 = 0
        reward2 = 0
        
        # Distance to exit reward (negative = closer is better)
        dist1 = np.sqrt((self.player1['rect'].x - self.exit_pos[0])**2 + 
                       (self.player1['rect'].y - self.exit_pos[1])**2)
        dist2 = np.sqrt((self.player2['rect'].x - self.exit_pos[0])**2 + 
                       (self.player2['rect'].y - self.exit_pos[1])**2)
        
        # Normalize distances
        max_dist = np.sqrt(self.SCREEN_WIDTH**2 + self.SCREEN_HEIGHT**2)
        
        # Proximity reward - DAHA GÜÇLÜ
        reward1 += (1 - dist1/max_dist) * 1.0  # 0.1'den 1.0'a
        reward2 += (1 - dist2/max_dist) * 1.0
        
        # Relative distance reward - rakipten daha yakın olmak
        if dist1 < dist2:
            reward1 += 0.5  # 0.05'ten 0.5'e
            reward2 -= 0.2
        elif dist2 < dist1:
            reward2 += 0.5
            reward1 -= 0.2
        
        # Win/lose rewards - daha dengeli
        if self.winner == 1:
            reward1 += 100  # Kazanma ödülünü artırdık
            reward2 -= 50
        elif self.winner == 2:
            reward1 -= 50
            reward2 += 100
        elif self.steps >= self.max_steps:  # Draw durumu
            # Draw durumunda her iki oyuncuya da ceza
            reward1 -= 30
            reward2 -= 30
        
        # Time penalty - biraz azaltalım draw çok fazla
        reward1 -= 0.05  # 0.1'den 0.05'e
        reward2 -= 0.05
        
        # Movement reward - hareket etmeyi teşvik et
        if abs(self.player1['vel_x']) > 0:
            reward1 += 0.001
        if abs(self.player2['vel_x']) > 0:
            reward2 += 0.001
        
        return reward1, reward2
    
    def render(self):
        if not self.render_mode:
            return
        
        self.screen.fill((240, 240, 240))
        
        # Draw platforms
        for platform in self.platforms:
            pygame.draw.rect(self.screen, (150, 150, 150), platform)
        
        for v_platform in self.v_platforms:
            pygame.draw.rect(self.screen, (120, 120, 120), v_platform)
        
        # Draw exit
        exit_rect = pygame.Rect(self.exit_pos[0], self.exit_pos[1], self.GRID_SIZE*2, self.GRID_SIZE*2)
        pygame.draw.rect(self.screen, (100, 255, 100), exit_rect)
        
        # Draw players
        pygame.draw.rect(self.screen, (100, 150, 255), self.player1['rect'])
        pygame.draw.rect(self.screen, (255, 100, 100), self.player2['rect'])
        
        pygame.display.flip()
        self.clock.tick(60)