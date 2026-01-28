import pygame
from pygame.locals import *
import random

pygame.init()

clock = pygame.time.Clock()
fps = 60

screen = None


# untuk debugging ke rasio awal (default)
def set_screens_rasio(full: bool = True):
    global screen, screen_width, screen_height
    if full == True:
        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN | pygame.HWSURFACE | pygame.DOUBLEBUF)
        screen_width, screen_height = screen.get_size()
    else:
        screen = pygame.display.set_mode((288, 512))
        screen_width, screen_height = (288, 512)
        
    
# variabel untuk set full atau tidak
set_full = True

# Gunakan fullscreen untuk Android
pygame.display.set_caption('Flappy Bird')
set_screens_rasio(set_full)

# ============================================================
# UKURAN REFERENSI (Base size untuk scaling)
# ============================================================
REF_WIDTH = 288
REF_HEIGHT = 512

# Hitung faktor scaling
scale_w = screen_width / REF_WIDTH
scale_h = screen_height / REF_HEIGHT
scale_factor = min(scale_w, scale_h) # Gunakan yang terkecil untuk menjaga proporsi

print(f"Screen: {screen_width}x{screen_height}")
print(f"Scale factors: width={scale_w:.2f}, height={scale_h:.2f}")
print(f"Using scale factor: {scale_factor:.2f}")

# ============================================================
# FUNGSI UNTUK SCALING
# ============================================================
def scale_value(value):
    """Scale nilai berdasarkan faktor scaling"""
    return int(value * scale_factor)

def scale_image(image_path, scale=1.0):
    """Load dan scale gambar"""
    img = pygame.image.load(image_path).convert_alpha().convert_alpha().convert_alpha()
    # Scale gambar
    new_width = int(img.get_width() * scale_factor * scale)
    new_height = int(img.get_height() * scale_factor * scale)
    return pygame.transform.scale(img, (new_width, new_height))

# ============================================================
# VARIABEL GAME (DI-SCALE OTOMATIS)
# ============================================================
# Game state
playing = False
show = False
wait_moment = 4  # detik
ground_scroll = 0

# Kecepatan dasar (untuk referensi 288x512)
BASE_SCROLL_SPEED = 4
BASE_GRAVITY = 0.5
BASE_JUMP_STRENGTH = -10
BASE_BIRD_MAX_VEL = 8

# Scale kecepatan berdasarkan ukuran layar
scroll_speed = scale_value(BASE_SCROLL_SPEED) * (scale_factor)  # Adjust untuk layar besar
gravity = BASE_GRAVITY * scale_factor * 1.25
jump_strength = BASE_JUMP_STRENGTH * scale_factor * 1.25
bird_max_vel = BASE_BIRD_MAX_VEL * scale_factor * 1.25

flying = False
game_over = False
pipe_gap = scale_value(200) * 0.75 # Scale pipe gap
pipe_frequency = scale_value(4000)  * 1.5 # milisekon (tetap sama, tidak perlu di-scale)
last_pipe = pygame.time.get_ticks() - pipe_frequency
score = 0
high_score = 0
pass_pipe = False

# ============================================================
# LOAD DAN SCALE GAMBAR
# ============================================================
# Background dan ground
bg = scale_image('../sprites/background-day.png', 1.0)
ground_img = scale_image('../sprites/base.png', 1.0)
ground_height = ground_img.get_height()

# Tombol
button_end_img = scale_image('../sprites/gameover.png', 1.0)
button_start_img = scale_image('../sprites/message.png', 1.0)

# ============================================================
# FUNGSI UTILITAS
# ============================================================
def reset_game():
    """Reset game ke state awal"""
    pipe_group.empty()
    
    # Posisi burung di-scale
    bird_x = scale_value(100)
    bird_y = screen_height // 2
    flappy.rect.x = bird_x
    flappy.rect.y = bird_y
    flappy.vel = 0
    flappy.clicked = False
    
    # Reset semua state game
    global flying, playing, game_over, score, pass_pipe, last_pipe, ground_scroll, wait_timer
    flying = False
    playing = False
    game_over = False
    score = 0
    pass_pipe = False
    last_pipe = pygame.time.get_ticks() - pipe_frequency
    ground_scroll = 0
    wait_timer = 0
    
    return score

# ============================================================
# KELAS BIRD DENGAN SCALING
# ============================================================
class Bird(pygame.sprite.Sprite):
    def __init__(self, x, y):
        pygame.sprite.Sprite.__init__(self)
        self.images = []
        self.index = 0
        self.counter = 0
        
        # Load dan scale gambar burung
        for ident in ['down', 'mid', 'up']:
            img = scale_image(f'../sprites/yellowbird-{ident}flap.png', 1.0)
            self.images.append(img)
        
        self.image = self.images[self.index]
        self.rect = self.image.get_rect()
        self.rect.center = [x, y]
        self.vel = 0
        self.clicked = False
    
    def update(self):
        # Bird hanya bergerak jika playing=True dan flying=True
        if not playing:
            self.vel = 0
            # Tetap animasi meski tidak playing
            self.counter += 1
            flap_cooldown = 5
            if self.counter > flap_cooldown:
                self.counter = 0
                self.index += 1
                if self.index >= len(self.images):
                    self.index = 0
            self.image = self.images[self.index]
            self.image = pygame.transform.rotate(self.images[self.index], 0)
            return
        
        if flying == True:
            # Apply gravity yang sudah di-scale
            self.vel += gravity
            if self.vel > bird_max_vel:
                self.vel = bird_max_vel
            if self.rect.bottom < screen_height - ground_height:
                self.rect.y += int(self.vel)
        
        if game_over == True:
            self.image = pygame.transform.rotate(self.images[self.index], -90)
            return
        
        # Handle jump dengan strength yang sudah di-scale
        if pygame.mouse.get_pressed()[0] == 1 and self.clicked == False:
            self.clicked = True
            self.vel += jump_strength
        if pygame.mouse.get_pressed()[0] == 0:
            self.clicked = False
        
        # Handle animation
        self.counter += 1
        flap_cooldown = 5
        if self.counter > flap_cooldown:
            self.counter = 0
            self.index += 1
            if self.index >= len(self.images):
                self.index = 0
        self.image = self.images[self.index]
        
        # Rotasi
        rotation = self.vel * -2
        rotation = max(-90, min(45, rotation))  # Clamp rotation
        self.image = pygame.transform.rotate(self.images[self.index], rotation)

# ============================================================
# KELAS PIPE DENGAN SCALING
# ============================================================
class Pipe(pygame.sprite.Sprite):
    def __init__(self, x, y, position):
        pygame.sprite.Sprite.__init__(self)
        self.image = scale_image('../sprites/pipe-green.png', 1.0)
        self.rect = self.image.get_rect()
        
        # Scale pipe position
        if position == 1:  # Top
            self.image = pygame.transform.flip(self.image, False, True)
            self.rect.bottomleft = [x, y - pipe_gap // 2]
        else:  # Bottom
            self.rect.topleft = [x, y + pipe_gap // 2]
    
    def update(self):
        # Pipe bergerak dengan speed yang sudah di-scale
        if playing:
            self.rect.x -= scroll_speed
            if self.rect.right < 0:
                self.kill()

# ============================================================
# KELAS SCORE DENGAN SCALING
# ============================================================
class Score_Draw:
    def __init__(self, x, y):
        # Load dan scale gambar angka
        self.images = [
            scale_image(f"../sprites/{i}.png", 1.0) for i in range(10)
        ]
        self.position = [x, y]
        self.index = 0
        self.image = self.images[self.index]
        
        # Get digit dimensions setelah scaling
        self.digit_width = self.images[0].get_width() if self.images else 20
        self.digit_height = self.images[0].get_height() if self.images else 20
    
    def update(self, counter):
        score_str = str(counter)
        total_width = len(score_str) * self.digit_width
        
        # Calculate position untuk center
        if len(score_str) == 1:
            # Single digit
            try:
                digit = int(score_str)
                self.image = self.images[digit]
                screen.blit(self.image, self.position)
            except:
                pass
        else:
            # Multiple digits - center them
            start_x = self.position[0] - (total_width // 2)
            for i, digit_char in enumerate(score_str):
                try:
                    digit = int(digit_char)
                    self.image = self.images[digit]
                    screen.blit(self.image, (start_x + i * self.digit_width, self.position[1]))
                except:
                    continue

# ============================================================
# KELAS BUTTON DENGAN SCALING
# ============================================================
class Button:
    def __init__(self, x, y, image, centered=True):
        self.image = image
        if centered:
            self.rect = self.image.get_rect(center=(x, y))
        else:
            self.rect = self.image.get_rect(topleft=(x, y))
    
    def draw(self):
        action = False
        pos = pygame.mouse.get_pos()
        
        # Check if mouse is over the button
        if self.rect.collidepoint(pos):
            if pygame.mouse.get_pressed()[0] == 1:
                action = True
        
        screen.blit(self.image, self.rect)
        return action

# ============================================================
# INISIALISASI GAME OBJECTS
# ============================================================
bird_group = pygame.sprite.Group()
pipe_group = pygame.sprite.Group()

# Posisi burung awal (di-scale)
bird_start_x = scale_value(100)
bird_start_y = screen_height // 2
flappy = Bird(bird_start_x, bird_start_y)
bird_group.add(flappy)

# Tombol dengan posisi yang di-scale
button_end = Button(
    screen_width // 2, 
    screen_height // 2, 
    button_end_img, 
    centered=True
)

button_start = Button(
    screen_width // 2, 
    screen_height // 2, 
    button_start_img, 
    centered=True
)

# Score position
score_x = screen_width // 2 - scale_value(15)
score_y = scale_value(20)
score_draw = Score_Draw(score_x, score_y)

# ============================================================
# GAME LOOP
# ============================================================
run = True
last_input_time = pygame.time.get_ticks()

while run:
    clock.tick(fps)
    
    current_time = pygame.time.get_ticks()
    
    # Cek jika tidak ada input selama wait_moment detik
    if not playing and not game_over:
        if current_time - last_input_time > wait_moment * 1000:
            reset_game()
    
    # Draw background
    bg_scaled = pygame.transform.scale(bg, (screen_width, screen_height))
    screen.blit(bg_scaled, (0, 0))
    
    bird_group.draw(screen)
    bird_group.update()
    
    pipe_group.draw(screen)
    
    # Draw ground dengan scrolling
    if playing:
        ground_scroll -= scroll_speed
        if abs(ground_scroll) > ground_img.get_width():
            ground_scroll = 0
    
    # Tiling untuk ground
    ground_x = ground_scroll
    while ground_x < screen_width:
        screen.blit(ground_img, (ground_x, screen_height - ground_height))
        ground_x += ground_img.get_width()
    
    # Check score
    if playing and len(pipe_group) > 0:
        if (bird_group.sprites()[0].rect.left > pipe_group.sprites()[0].rect.left and
            bird_group.sprites()[0].rect.right < pipe_group.sprites()[0].rect.right and
            pass_pipe == False):
            pass_pipe = True
        
        if pass_pipe == True:
            if bird_group.sprites()[0].rect.left > pipe_group.sprites()[0].rect.right:
                score += 1
                pass_pipe = False
    
    # Draw score
    score_draw.update(score)
    
    # Check collisions
    if playing:
        if pygame.sprite.groupcollide(bird_group, pipe_group, False, False) or flappy.rect.top < 0:
            game_over = True
            playing = False
            flying = False
        
        # Check ground collision
        ground_collision_y = screen_height - ground_height
        if flappy.rect.bottom >= ground_collision_y:
            game_over = True
            flying = False
            playing = False
    
    # Generate pipes
    if playing and flying and not game_over:
        time_now = pygame.time.get_ticks()
        if time_now - last_pipe > pipe_frequency:
            # Scale random height range
            pipe_height_variation = random.randint(-100, 100) * scale_factor
            center_y = screen_height // 2 + int(pipe_height_variation)
            
            btm_pipe = Pipe(screen_width, center_y, -1)
            top_pipe = Pipe(screen_width, center_y, 1)
            pipe_group.add(btm_pipe)
            pipe_group.add(top_pipe)
            last_pipe = time_now
    
    # Update pipes
    if playing:
        pipe_group.update()
    
    # Game Over Screen
    if game_over == True:
        if button_end.draw() == True:
            reset_game()
            last_input_time = pygame.time.get_ticks()
    
    # Start Screen
    if playing == False and flying == False and game_over == False and show == False:
        if button_start.draw() == True:
            playing = True
            flying = True
            show = True
            last_input_time = pygame.time.get_ticks()
    
    # Update high score
    if score > high_score:
        high_score = score
    
    # Event handling
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            run = False
        
        # Handle Android back button
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE or event.key == pygame.K_AC_BACK:
                run = False
        
        # Input mouse
        if event.type == pygame.MOUSEBUTTONDOWN:
            last_input_time = pygame.time.get_ticks()
            
            if playing == False and flying == False and game_over == False:
                playing = True
                flying = True
    
    pygame.display.flip()

pygame.quit()