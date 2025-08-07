import pygame
import sys
import json
import os

# Oyun ayarları
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60
GRAVITY = 0.5
JUMP_STRENGTH = -12
PLAYER_SIZE = 30
GRID_SIZE = 20

# Renkler
BG_COLOR = (240, 240, 240)
WALL_COLOR = (50, 50, 50)
PLATFORM_COLOR = (150, 150, 150)
VERTICAL_PLATFORM_COLOR = (120, 120, 120)
MOVABLE_COLOR_1 = (255, 200, 100)
MOVABLE_COLOR_2 = (200, 150, 255) 
MOVABLE_COLOR_3 = (150, 255, 200)
PLAYER1_COLOR = (100, 150, 255)
PLAYER2_COLOR = (255, 100, 100)
EXIT_COLOR = (100, 255, 100)
SPAWN_COLOR = (255, 255, 100)
GRID_COLOR = (220, 220, 220)
TEXT_COLOR = (80, 80, 80)
SELECTED_COLOR = (255, 200, 100)

class MovableBlock:
    def __init__(self, x, y, size):
        self.size = size  # 1, 2, or 3 (grid units)
        self.rect = pygame.Rect(x, y, size * GRID_SIZE, size * GRID_SIZE)
        self.vel_y = 0
        self.dragging = False
        self.drag_offset = (0, 0)
        
    def update(self, platforms):
        if not self.dragging:
            # Yerçekimi
            self.vel_y += GRAVITY
            if self.vel_y > 10:
                self.vel_y = 10
                
            # Hareketi uygula
            self.rect.y += self.vel_y
            
            # Platform çarpışması
            for platform in platforms:
                if self.rect.colliderect(platform):
                    if self.vel_y > 0:  # Düşüyor
                        self.rect.bottom = platform.top
                        self.vel_y = 0
                        
            # Zemin kontrolü
            if self.rect.bottom > SCREEN_HEIGHT:
                self.rect.bottom = SCREEN_HEIGHT
                self.vel_y = 0
                
    def draw(self, screen):
        color = [MOVABLE_COLOR_1, MOVABLE_COLOR_2, MOVABLE_COLOR_3][self.size - 1]
        pygame.draw.rect(screen, color, self.rect)
        pygame.draw.rect(screen, WALL_COLOR, self.rect, 2)
        
        # Boyut göstergesi
        font = pygame.font.Font(None, 20)
        text = font.render(f"{self.size}x{self.size}", True, WALL_COLOR)
        text_rect = text.get_rect(center=self.rect.center)
        screen.blit(text, text_rect)

class Player:
    def __init__(self, x, y, color, controls):
        self.rect = pygame.Rect(x, y, PLAYER_SIZE, PLAYER_SIZE)
        self.color = color
        self.vel_y = 0
        self.vel_x = 0
        self.on_ground = False
        self.on_player = False
        self.controls = controls
        self.pushing_block = None
        
    def update(self, other_player, platforms, v_platforms, movable_blocks):
        keys = pygame.key.get_pressed()
        
        # Yatay hareket
        old_x = self.rect.x
        self.vel_x = 0
        if keys[self.controls['left']]:
            self.vel_x = -4
        if keys[self.controls['right']]:
            self.vel_x = 4
            
        # Zıplama
        if keys[self.controls['jump']] and (self.on_ground or self.on_player):
            self.vel_y = JUMP_STRENGTH
        
        # Yerçekimi
        self.vel_y += GRAVITY
        if self.vel_y > 15:
            self.vel_y = 15
            
        # Hareketi uygula
        self.rect.x += self.vel_x
        self.rect.y += self.vel_y
        
        # Yatay platform çarpışması
        self.on_ground = False
        for platform in platforms:
            if self.rect.colliderect(platform):
                if self.vel_y > 0:  # Düşüyor
                    self.rect.bottom = platform.top
                    self.vel_y = 0
                    self.on_ground = True
                elif self.vel_y < 0:  # Zıplıyor
                    self.rect.top = platform.bottom
                    self.vel_y = 0
                    
        # Dikey platform çarpışması
        for v_platform in v_platforms:
            if self.rect.colliderect(v_platform):
                if self.vel_x > 0:  # Sağa gidiyor
                    self.rect.right = v_platform.left
                elif self.vel_x < 0:  # Sola gidiyor
                    self.rect.left = v_platform.right
                if abs(self.vel_y) > 0:
                    if self.rect.centery < v_platform.centery:
                        self.rect.bottom = v_platform.top
                        self.vel_y = 0
                        self.on_ground = True
                    else:
                        self.rect.top = v_platform.bottom
                        self.vel_y = 0
        
        # Hareketli blok çarpışması ve itme
        self.pushing_block = None
        for block in movable_blocks:
            if self.rect.colliderect(block.rect):
                # Üstte durma
                if self.vel_y > 0 and self.rect.bottom - 10 < block.rect.top:
                    self.rect.bottom = block.rect.top
                    self.vel_y = 0
                    self.on_ground = True
                # Yandan itme
                elif abs(self.vel_x) > 0:
                    push_force = 3
                    if self.rect.centerx < block.rect.centerx:
                        # Sağa it
                        block.rect.x += push_force
                        self.rect.right = block.rect.left
                    else:
                        # Sola it
                        block.rect.x -= push_force
                        self.rect.left = block.rect.right
                    self.pushing_block = block
        
        # Ekran sınırları
        if self.rect.left < 0:
            self.rect.left = 0
        if self.rect.right > SCREEN_WIDTH:
            self.rect.right = SCREEN_WIDTH
        if self.rect.top < 0:
            self.rect.top = 0
            self.vel_y = 0
        if self.rect.bottom > SCREEN_HEIGHT:
            self.rect.bottom = SCREEN_HEIGHT
            self.vel_y = 0
            self.on_ground = True
            
        # Diğer oyuncunun üstüne basma
        self.on_player = False
        if self.vel_y > 0 and other_player:
            if (self.rect.bottom > other_player.rect.top and 
                self.rect.bottom < other_player.rect.top + 20 and
                self.rect.left < other_player.rect.right and
                self.rect.right > other_player.rect.left):
                self.rect.bottom = other_player.rect.top
                self.vel_y = 0
                self.on_player = True
                
    def draw(self, screen):
        pygame.draw.rect(screen, self.color, self.rect)
        pygame.draw.rect(screen, (0, 0, 0), self.rect, 2)

class LevelEditor:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Harita Editörü ve Oyun")
        self.clock = pygame.time.Clock()
        self.running = True
        self.mode = "EDITOR"  # EDITOR veya PLAY
        self.current_level = 1
        
        # Editör değişkenleri
        self.selected_tool = "H_PLATFORM"  # H_PLATFORM, V_PLATFORM, BLOCK_1, BLOCK_2, BLOCK_3, EXIT, SPAWN1, SPAWN2, ERASE
        self.platforms = []  # Yatay platformlar
        self.v_platforms = []  # Dikey platformlar
        self.movable_blocks = []  # Hareketli bloklar
        self.exit_pos = None
        self.spawn1_pos = (100, 400)
        self.spawn2_pos = (200, 400)
        self.show_grid = True
        
        # Oyun değişkenleri
        self.player1 = None
        self.player2 = None
        self.winner = None
        
        # Font
        self.font = pygame.font.Font(None, 18)
        self.big_font = pygame.font.Font(None, 36)
        
    def snap_to_grid(self, pos):
        x = (pos[0] // GRID_SIZE) * GRID_SIZE
        y = (pos[1] // GRID_SIZE) * GRID_SIZE
        return x, y
        
    def handle_editor_click(self, pos):
        # Üst menü kontrolü
        if pos[1] < 80:
            return
            
        grid_pos = self.snap_to_grid(pos)
        
        if self.selected_tool == "H_PLATFORM":
            # Yatay platform ekle
            new_rect = pygame.Rect(grid_pos[0], grid_pos[1], GRID_SIZE * 3, GRID_SIZE)
            for platform in self.platforms:
                if platform.colliderect(new_rect):
                    return
            self.platforms.append(new_rect)
            
        elif self.selected_tool == "V_PLATFORM":
            # Dikey platform ekle
            new_rect = pygame.Rect(grid_pos[0], grid_pos[1], GRID_SIZE, GRID_SIZE * 3)
            for platform in self.v_platforms:
                if platform.colliderect(new_rect):
                    return
            self.v_platforms.append(new_rect)
            
        elif self.selected_tool.startswith("BLOCK_"):
            # Hareketli blok ekle
            size = int(self.selected_tool.split("_")[1])
            new_block = MovableBlock(grid_pos[0], grid_pos[1], size)
            self.movable_blocks.append(new_block)
            
        elif self.selected_tool == "EXIT":
            self.exit_pos = grid_pos
            
        elif self.selected_tool == "SPAWN1":
            self.spawn1_pos = grid_pos
            
        elif self.selected_tool == "SPAWN2":
            self.spawn2_pos = grid_pos
            
        elif self.selected_tool == "ERASE":
            # Platform sil
            for platform in self.platforms[:]:
                if platform.collidepoint(pos):
                    self.platforms.remove(platform)
                    break
            # Dikey platform sil
            for v_platform in self.v_platforms[:]:
                if v_platform.collidepoint(pos):
                    self.v_platforms.remove(v_platform)
                    break
            # Hareketli blok sil
            for block in self.movable_blocks[:]:
                if block.rect.collidepoint(pos):
                    self.movable_blocks.remove(block)
                    break
            # Çıkış sil
            if self.exit_pos and pygame.Rect(self.exit_pos[0], self.exit_pos[1], GRID_SIZE*2, GRID_SIZE*2).collidepoint(pos):
                self.exit_pos = None
                
    def start_game(self):
        if not self.spawn1_pos or not self.spawn2_pos:
            return
            
        self.mode = "PLAY"
        self.winner = None
        self.player1 = Player(self.spawn1_pos[0], self.spawn1_pos[1], PLAYER1_COLOR,
                              {'left': pygame.K_a, 'right': pygame.K_d, 'jump': pygame.K_w})
        self.player2 = Player(self.spawn2_pos[0], self.spawn2_pos[1], PLAYER2_COLOR,
                              {'left': pygame.K_LEFT, 'right': pygame.K_RIGHT, 'jump': pygame.K_UP})
        
        # Blokları sıfırla
        level_file = f'levels/level_{self.current_level}.json'
        if os.path.exists(level_file):
            self.load_level(self.current_level)
        
    def check_winner(self):
        if not self.exit_pos:
            return False
            
        exit_rect = pygame.Rect(self.exit_pos[0], self.exit_pos[1], GRID_SIZE*2, GRID_SIZE*2)
        
        if self.player1.rect.colliderect(exit_rect):
            self.winner = "Mavi"
            return True
        if self.player2.rect.colliderect(exit_rect):
            self.winner = "Kırmızı"
            return True
        return False
        
    def save_level(self, level_num=None):
        if level_num is None:
            level_num = self.current_level
            
        # levels klasörü yoksa oluştur
        if not os.path.exists('levels'):
            os.makedirs('levels')
            
        level_data = {
            'platforms': [(p.x, p.y, p.width, p.height) for p in self.platforms],
            'v_platforms': [(p.x, p.y, p.width, p.height) for p in self.v_platforms],
            'movable_blocks': [(b.rect.x, b.rect.y, b.size) for b in self.movable_blocks],
            'exit_pos': self.exit_pos,
            'spawn1_pos': self.spawn1_pos,
            'spawn2_pos': self.spawn2_pos
        }
        
        filename = f'levels/level_{level_num}.json'
        with open(filename, 'w') as f:
            json.dump(level_data, f)
        print(f"Level {level_num} kaydedildi!")
            
    def load_level(self, level_num=None):
        if level_num is None:
            level_num = self.current_level
            
        filename = f'levels/level_{level_num}.json'
        if os.path.exists(filename):
            with open(filename, 'r') as f:
                level_data = json.load(f)
                self.platforms = [pygame.Rect(*p) for p in level_data.get('platforms', [])]
                self.v_platforms = [pygame.Rect(*p) for p in level_data.get('v_platforms', [])]
                self.movable_blocks = [MovableBlock(x, y, size) for x, y, size in level_data.get('movable_blocks', [])]
                self.exit_pos = level_data.get('exit_pos')
                self.spawn1_pos = level_data.get('spawn1_pos', (100, 400))
                self.spawn2_pos = level_data.get('spawn2_pos', (200, 400))
                self.current_level = level_num
                print(f"Level {level_num} yüklendi!")
        else:
            print(f"Level {level_num} bulunamadı!")
            
    def clear_level(self):
        self.platforms = []
        self.v_platforms = []
        self.movable_blocks = []
        self.exit_pos = None
        self.spawn1_pos = (100, 400)
        self.spawn2_pos = (200, 400)
                
    def draw_editor(self):
        self.screen.fill(BG_COLOR)
        
        # Grid çiz
        if self.show_grid:
            for x in range(0, SCREEN_WIDTH, GRID_SIZE):
                pygame.draw.line(self.screen, GRID_COLOR, (x, 80), (x, SCREEN_HEIGHT), 1)
            for y in range(80, SCREEN_HEIGHT, GRID_SIZE):
                pygame.draw.line(self.screen, GRID_COLOR, (0, y), (SCREEN_WIDTH, y), 1)
        
        # Yatay platformları çiz
        for platform in self.platforms:
            pygame.draw.rect(self.screen, PLATFORM_COLOR, platform)
            pygame.draw.rect(self.screen, WALL_COLOR, platform, 2)
            
        # Dikey platformları çiz
        for v_platform in self.v_platforms:
            pygame.draw.rect(self.screen, VERTICAL_PLATFORM_COLOR, v_platform)
            pygame.draw.rect(self.screen, WALL_COLOR, v_platform, 2)
            
        # Hareketli blokları çiz
        for block in self.movable_blocks:
            block.draw(self.screen)
            
        # Çıkış çiz
        if self.exit_pos:
            exit_rect = pygame.Rect(self.exit_pos[0], self.exit_pos[1], GRID_SIZE*2, GRID_SIZE*2)
            pygame.draw.rect(self.screen, EXIT_COLOR, exit_rect)
            pygame.draw.rect(self.screen, (0, 100, 0), exit_rect, 2)
            
        # Spawn noktaları çiz
        if self.spawn1_pos:
            spawn_rect = pygame.Rect(self.spawn1_pos[0], self.spawn1_pos[1], PLAYER_SIZE, PLAYER_SIZE)
            pygame.draw.rect(self.screen, PLAYER1_COLOR, spawn_rect, 2)
            text = self.font.render("P1", True, PLAYER1_COLOR)
            self.screen.blit(text, (self.spawn1_pos[0]+5, self.spawn1_pos[1]+5))
            
        if self.spawn2_pos:
            spawn_rect = pygame.Rect(self.spawn2_pos[0], self.spawn2_pos[1], PLAYER_SIZE, PLAYER_SIZE)
            pygame.draw.rect(self.screen, PLAYER2_COLOR, spawn_rect, 2)
            text = self.font.render("P2", True, PLAYER2_COLOR)
            self.screen.blit(text, (self.spawn2_pos[0]+5, self.spawn2_pos[1]+5))
            
        # Üst menü
        pygame.draw.rect(self.screen, WALL_COLOR, (0, 0, SCREEN_WIDTH, 80))
        
        # Araç butonları - İlk satır
        tools_row1 = [
            ("Yatay", "H_PLATFORM", 10),
            ("Dikey", "V_PLATFORM", 70),
            ("1x1", "BLOCK_1", 130),
            ("2x2", "BLOCK_2", 180),
            ("3x3", "BLOCK_3", 230),
            ("Çıkış", "EXIT", 280),
            ("P1", "SPAWN1", 340),
            ("P2", "SPAWN2", 380),
            ("Sil", "ERASE", 420),
        ]
        
        for name, tool, x in tools_row1:
            color = SELECTED_COLOR if self.selected_tool == tool else (200, 200, 200)
            if tool.startswith("BLOCK_"):
                size = int(tool.split("_")[1])
                color = [MOVABLE_COLOR_1, MOVABLE_COLOR_2, MOVABLE_COLOR_3][size - 1] if self.selected_tool == tool else (200, 200, 200)
            pygame.draw.rect(self.screen, color, (x, 5, 50, 30))
            pygame.draw.rect(self.screen, WALL_COLOR, (x, 5, 50, 30), 2)
            text = self.font.render(name, True, WALL_COLOR)
            text_rect = text.get_rect(center=(x+25, 20))
            self.screen.blit(text, text_rect)
            
        # Kontrol butonları - İkinci satır
        play_btn = pygame.Rect(10, 40, 50, 30)
        save_btn = pygame.Rect(70, 40, 50, 30)
        load_btn = pygame.Rect(130, 40, 50, 30)
        clear_btn = pygame.Rect(190, 40, 50, 30)
        grid_btn = pygame.Rect(250, 40, 50, 30)
        
        pygame.draw.rect(self.screen, (100, 255, 100), play_btn)
        pygame.draw.rect(self.screen, (100, 150, 255), save_btn)
        pygame.draw.rect(self.screen, (255, 150, 100), load_btn)
        pygame.draw.rect(self.screen, (255, 100, 100), clear_btn)
        pygame.draw.rect(self.screen, (200, 200, 200), grid_btn)
        
        for btn in [play_btn, save_btn, load_btn, clear_btn, grid_btn]:
            pygame.draw.rect(self.screen, WALL_COLOR, btn, 2)
            
        self.screen.blit(self.font.render("OYNA", True, WALL_COLOR), (play_btn.x+10, play_btn.y+8))
        self.screen.blit(self.font.render("KAYDET", True, WALL_COLOR), (save_btn.x+3, save_btn.y+8))
        self.screen.blit(self.font.render("YÜKLE", True, WALL_COLOR), (load_btn.x+6, load_btn.y+8))
        self.screen.blit(self.font.render("TEMİZLE", True, WALL_COLOR), (clear_btn.x+2, clear_btn.y+8))
        self.screen.blit(self.font.render("GRID", True, WALL_COLOR), (grid_btn.x+10, grid_btn.y+8))
        
        # Level seçici
        level_text = self.font.render(f"Level: {self.current_level}", True, (255, 255, 255))
        self.screen.blit(level_text, (320, 48))
        
        # Level butonları
        for i in range(1, 7):
            x = 380 + (i-1) * 35
            color = SELECTED_COLOR if self.current_level == i else (150, 150, 150)
            btn = pygame.Rect(x, 40, 30, 30)
            pygame.draw.rect(self.screen, color, btn)
            pygame.draw.rect(self.screen, WALL_COLOR, btn, 2)
            text = self.font.render(str(i), True, WALL_COLOR)
            text_rect = text.get_rect(center=btn.center)
            self.screen.blit(text, text_rect)
            
        # Kısayollar
        info = self.font.render("ESC:Çık | 1-6:Level Seç | S:Kaydet | L:Yükle | C:Temizle | G:Grid", True, (200, 200, 200))
        self.screen.blit(info, (480, 5))
        
    def draw_game(self):
        self.screen.fill(BG_COLOR)
        
        # Yatay platformları çiz
        for platform in self.platforms:
            pygame.draw.rect(self.screen, PLATFORM_COLOR, platform)
            pygame.draw.rect(self.screen, WALL_COLOR, platform, 2)
            
        # Dikey platformları çiz
        for v_platform in self.v_platforms:
            pygame.draw.rect(self.screen, VERTICAL_PLATFORM_COLOR, v_platform)
            pygame.draw.rect(self.screen, WALL_COLOR, v_platform, 2)
            
        # Hareketli blokları çiz ve güncelle
        for block in self.movable_blocks:
            block.update(self.platforms + self.v_platforms)
            block.draw(self.screen)
            
        # Çıkış çiz
        if self.exit_pos:
            exit_rect = pygame.Rect(self.exit_pos[0], self.exit_pos[1], GRID_SIZE*2, GRID_SIZE*2)
            pygame.draw.rect(self.screen, EXIT_COLOR, exit_rect)
            pygame.draw.rect(self.screen, (0, 100, 0), exit_rect, 2)
            
        # Oyuncuları çiz
        if self.player1:
            self.player1.draw(self.screen)
        if self.player2:
            self.player2.draw(self.screen)
            
        # UI
        info = self.font.render(f"Level {self.current_level} | ESC: Editöre Dön | R: Yeniden", True, TEXT_COLOR)
        self.screen.blit(info, (10, 10))
        
        # Kazanan
        if self.winner:
            win_text = self.big_font.render(f"{self.winner} Kazandı!", True, TEXT_COLOR)
            text_rect = win_text.get_rect(center=(SCREEN_WIDTH // 2, 100))
            self.screen.blit(win_text, text_rect)
            
    def run(self):
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        if self.mode == "PLAY":
                            self.mode = "EDITOR"
                        else:
                            self.running = False
                            
                    elif event.key == pygame.K_r and self.mode == "PLAY":
                        self.start_game()
                        
                    # Editör kısayolları
                    elif self.mode == "EDITOR":
                        # Level seçimi
                        if pygame.K_1 <= event.key <= pygame.K_6:
                            self.current_level = event.key - pygame.K_0
                            self.load_level(self.current_level)
                        elif event.key == pygame.K_s:
                            self.save_level()
                        elif event.key == pygame.K_l:
                            self.load_level()
                        elif event.key == pygame.K_c:
                            self.clear_level()
                        elif event.key == pygame.K_SPACE:
                            self.start_game()
                        elif event.key == pygame.K_g:
                            self.show_grid = not self.show_grid
                            
                elif event.type == pygame.MOUSEBUTTONDOWN and self.mode == "EDITOR":
                    pos = pygame.mouse.get_pos()
                    
                    # Üst menü butonları
                    if pos[1] < 80:
                        # İlk satır araçları
                        if pos[1] < 35:
                            if 10 <= pos[0] <= 60:
                                self.selected_tool = "H_PLATFORM"
                            elif 70 <= pos[0] <= 120:
                                self.selected_tool = "V_PLATFORM"
                            elif 130 <= pos[0] <= 180:
                                self.selected_tool = "BLOCK_1"
                            elif 180 <= pos[0] <= 230:
                                self.selected_tool = "BLOCK_2"
                            elif 230 <= pos[0] <= 280:
                                self.selected_tool = "BLOCK_3"
                            elif 280 <= pos[0] <= 330:
                                self.selected_tool = "EXIT"
                            elif 340 <= pos[0] <= 390:
                                self.selected_tool = "SPAWN1"
                            elif 380 <= pos[0] <= 430:
                                self.selected_tool = "SPAWN2"
                            elif 420 <= pos[0] <= 470:
                                self.selected_tool = "ERASE"
                        # İkinci satır kontroller
                        else:
                            if 10 <= pos[0] <= 60:
                                self.start_game()
                            elif 70 <= pos[0] <= 120:
                                self.save_level()
                            elif 130 <= pos[0] <= 180:
                                self.load_level()
                            elif 190 <= pos[0] <= 240:
                                self.clear_level()
                            elif 250 <= pos[0] <= 300:
                                self.show_grid = not self.show_grid
                            # Level butonları
                            elif 380 <= pos[0] <= 590:
                                level = ((pos[0] - 380) // 35) + 1
                                if 1 <= level <= 6:
                                    self.current_level = level
                                    self.load_level(level)
                    else:
                        self.handle_editor_click(pos)
                        
            # Oyun güncellemeleri
            if self.mode == "PLAY" and not self.winner:
                if self.player1 and self.player2:
                    self.player1.update(self.player2, self.platforms, self.v_platforms, self.movable_blocks)
                    self.player2.update(self.player1, self.platforms, self.v_platforms, self.movable_blocks)
                    self.check_winner()
                    
            # Çizim
            if self.mode == "EDITOR":
                self.draw_editor()
            else:
                self.draw_game()
                
            pygame.display.flip()
            self.clock.tick(FPS)
            
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    editor = LevelEditor()
    editor.run()