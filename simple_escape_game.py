import pygame
import sys

# Oyun ayarları
SCREEN_WIDTH = 400
SCREEN_HEIGHT = 600
FPS = 60
GRAVITY = 0.5
JUMP_STRENGTH = -12
PLAYER_SIZE = 30

# Minimal renkler
BG_COLOR = (240, 240, 240)
WALL_COLOR = (50, 50, 50)
PLAYER1_COLOR = (100, 150, 255)
PLAYER2_COLOR = (255, 100, 100)
EXIT_COLOR = (100, 255, 100)
TEXT_COLOR = (80, 80, 80)

class Player:
    def __init__(self, x, y, color, controls):
        self.rect = pygame.Rect(x, y, PLAYER_SIZE, PLAYER_SIZE)
        self.color = color
        self.vel_y = 0
        self.vel_x = 0
        self.on_ground = False
        self.on_player = False
        self.controls = controls
        
    def update(self, other_player, box_rect):
        keys = pygame.key.get_pressed()
        
        # Yatay hareket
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
        
        # Kutu sınırları
        # Sol ve sağ duvar
        if self.rect.left < box_rect.left:
            self.rect.left = box_rect.left
            self.vel_x = 0
        # Sağ duvar kontrolü (çıkış hariç)
        if self.rect.right > box_rect.right:
            # Çıkış bölgesinde değilse durdur
            if self.rect.centery > 250:  # Çıkış yerden 250 piksel yukarıda
                self.rect.right = box_rect.right
                self.vel_x = 0
                
        # Zemin kontrolü
        self.on_ground = False
        if self.rect.bottom >= box_rect.bottom:
            self.rect.bottom = box_rect.bottom
            self.vel_y = 0
            self.on_ground = True
            
        # Tavan kontrolü
        if self.rect.top <= box_rect.top:
            self.rect.top = box_rect.top
            self.vel_y = 0
            
        # Diğer oyuncunun üstüne basma kontrolü
        self.on_player = False
        if self.vel_y > 0:  # Düşüyorsa
            if (self.rect.bottom > other_player.rect.top and 
                self.rect.bottom < other_player.rect.top + 20 and
                self.rect.left < other_player.rect.right and
                self.rect.right > other_player.rect.left):
                self.rect.bottom = other_player.rect.top
                self.vel_y = 0
                self.on_player = True
                
    def draw(self, screen):
        pygame.draw.rect(screen, self.color, self.rect)

class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Kaçış Oyunu")
        self.clock = pygame.time.Clock()
        self.running = True
        self.winner = None
        
        # Oyun kutusu
        self.box_rect = pygame.Rect(50, 100, 300, 450)
        
        # Çıkış bölgesi (sağ üstte)
        self.exit_rect = pygame.Rect(350, 200, 50, 50)
        
        # Oyuncular
        self.player1 = Player(100, 500, PLAYER1_COLOR, 
                              {'left': pygame.K_a, 'right': pygame.K_d, 'jump': pygame.K_w})
        self.player2 = Player(250, 500, PLAYER2_COLOR,
                              {'left': pygame.K_LEFT, 'right': pygame.K_RIGHT, 'jump': pygame.K_UP})
        
        # Font
        self.font = pygame.font.Font(None, 24)
        
    def check_winner(self):
        # Çıkış kontrolü - oyuncu kutu dışına çıktı mı?
        if self.player1.rect.right > self.box_rect.right and self.player1.rect.centery < 250:
            self.winner = "Mavi"
            return True
        if self.player2.rect.right > self.box_rect.right and self.player2.rect.centery < 250:
            self.winner = "Kırmızı"
            return True
        return False
        
    def draw(self):
        self.screen.fill(BG_COLOR)
        
        # Kutu çiz
        pygame.draw.rect(self.screen, WALL_COLOR, self.box_rect, 3)
        
        # Çıkış işareti (basit dikdörtgen)
        pygame.draw.rect(self.screen, EXIT_COLOR, 
                        (self.box_rect.right - 3, 200, 53, 50))
        
        # Oyuncuları çiz
        self.player1.draw(self.screen)
        self.player2.draw(self.screen)
        
        # Minimal UI
        info = self.font.render("ESC: Çıkış", True, TEXT_COLOR)
        self.screen.blit(info, (10, 10))
        
        if not self.winner:
            hint = self.font.render("→ Çıkış", True, EXIT_COLOR)
            self.screen.blit(hint, (320, 175))
        
        # Kazanan
        if self.winner:
            win_text = self.font.render(f"{self.winner} Kazandı! (R: Tekrar)", True, TEXT_COLOR)
            text_rect = win_text.get_rect(center=(SCREEN_WIDTH // 2, 50))
            self.screen.blit(win_text, text_rect)
        
    def reset(self):
        self.winner = None
        self.player1.rect.x = 100
        self.player1.rect.y = 500
        self.player1.vel_y = 0
        self.player2.rect.x = 250
        self.player2.rect.y = 500
        self.player2.vel_y = 0
        
    def run(self):
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.running = False
                    elif event.key == pygame.K_r and self.winner:
                        self.reset()
                        
            if not self.winner:
                # Oyuncuları güncelle
                self.player1.update(self.player2, self.box_rect)
                self.player2.update(self.player1, self.box_rect)
                
                # Kazanan kontrolü
                self.check_winner()
                
            # Çiz
            self.draw()
            pygame.display.flip()
            self.clock.tick(FPS)
            
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = Game()
    game.run()