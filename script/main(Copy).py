import pygame
from pygame.locals import *
import random

pygame.init()

clock = pygame.time.Clock()
fps = 60

screen_width = 288
screen_height = 512

screen = pygame.display.set_mode((screen_width, screen_height))
pygame.display.set_caption('Flappy Bird')

# define game variables
playing = False  # Game belum dimulai, akan menampilkan message.png
show = False
wait_moment = 4  # sekon - waktu tunggu sebelum kembali ke start screen
wait_timer = 0  # timer untuk menunggu input
ground_scroll = 0
scroll_speed = 4
flying = False
game_over = False
pipe_gap = 200
pipe_frequency = 1500  # milisekon
last_pipe = pygame.time.get_ticks() - pipe_frequency
score = 0
high_score = 0
pass_pipe = False

# load image
bg = pygame.image.load('../sprites/background-day.png')
ground_img = pygame.image.load('../sprites/base.png')

bg = pygame.transform.scale(bg, (screen_width, screen_height))
ground_img = pygame.transform.scale(ground_img, (screen_width + 50, ground_img.get_height()))

button_end_img = pygame.image.load('../sprites/gameover.png')
button_start_img = pygame.image.load('../sprites/message.png')

def reset_game():
    pipe_group.empty()
    flappy.rect.x = 100
    flappy.rect.y = int(screen_height / 2)
    flappy.vel = 0  # Reset velocity
    flappy.clicked = False
    
    # Reset semua state game
    global flying, playing, game_over, score, pass_pipe, last_pipe, ground_scroll, wait_timer
    flying = False
    playing = False  # Reset ke state menunggu
    game_over = False
    score = 0
    pass_pipe = False
    last_pipe = pygame.time.get_ticks() - pipe_frequency
    ground_scroll = 0
    wait_timer = 0  # Reset wait timer
    
    return score

class Bird(pygame.sprite.Sprite):
    def __init__(self, x, y):
        pygame.sprite.Sprite.__init__(self)
        self.images = []
        self.index = 0
        self.counter = 0
        for ident in ['down', 'mid', 'up']:
            img = pygame.image.load(f'../sprites/yellowbird-{ident}flap.png')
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
            self.image = pygame.transform.rotate(self.images[self.index], 0)  # Tidak miring
            return
        
        if flying == True:
            self.vel += 0.5
            if self.vel > 8:
                self.vel = 8
            if self.rect.bottom < 480:
                self.rect.y += int(self.vel)
        
        if game_over == True:
            self.image = pygame.transform.rotate(self.images[self.index], -90)
            return
        
        # Handle jump hanya jika playing=True
        if pygame.mouse.get_pressed()[0] == 1 and self.clicked == False:
            self.clicked = True
            self.vel -= 10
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
        self.image = pygame.transform.rotate(self.images[self.index], self.vel * -2)

class Pipe(pygame.sprite.Sprite):
    def __init__(self, x, y, potition):
        pygame.sprite.Sprite.__init__(self)
        self.image = pygame.image.load('../sprites/pipe-green.png')
        self.rect = self.image.get_rect()
        # potition 1 is top, -1 is bottom
        if potition == 1:
            self.image = pygame.transform.flip(self.image, False, True)
            self.rect.bottomleft = [x, y - int(pipe_gap / 2)]
        if potition == -1:
            self.rect.topleft = [x, y]
        
    def update(self):
        # Pipe hanya bergerak jika playing=True
        if playing:
            self.rect.x -= scroll_speed
            if self.rect.right < 0:
                self.kill()

class Score_Draw:
    def __init__(self, x, y):
        self.images = [
            pygame.image.load(f"../sprites/{i}.png") for i in range(10)
        ]
        self.potition = [x, y]
        self.index = 0
        self.image = self.images[self.index]
        
    def update(self, counter):
        if counter < 10:
            self.index = counter
            self.image = self.images[self.index]
            screen.blit(self.image, self.potition)
        elif counter < 100:
            self.potition[0] -= 10
            for i in map(int, str(counter)):
                self.index = i
                self.image = self.images[self.index]
                screen.blit(self.image, self.potition)
                self.potition[0] += 20
            self.potition[0] -= 40

class Button:
    def __init__(self, x, y, image):
        self.image = image
        self.rect = self.image.get_rect()
        self.rect.topleft = (x, y)
        
    def draw(self):
        action = False
        pos = pygame.mouse.get_pos()
        
        # check if mouse is over the button
        if self.rect.collidepoint(pos):
            if pygame.mouse.get_pressed()[0] == 1:
                action = True
        
        screen.blit(self.image, (self.rect.x, self.rect.y))
        return action

bird_group = pygame.sprite.Group()
pipe_group = pygame.sprite.Group()

flappy = Bird(100, int(screen_height / 2))
bird_group.add(flappy)

button_end = Button(screen_width // 2 - 100, screen_height // 2 - 100, button_end_img)
button_start = Button(screen_width // 2 - 100, screen_height // 2 - 100, button_start_img)

score_draw = Score_Draw(int(screen_width / 2), 20)

run = True
last_input_time = pygame.time.get_ticks()  # Waktu terakhir ada input

while run:
    clock.tick(fps)
    
    current_time = pygame.time.get_ticks()
    
    # Cek jika tidak ada input selama wait_moment detik
    if not playing and not game_over:
        if current_time - last_input_time > wait_moment * 1000:
            # Reset ke state awal sepenuhnya
            reset_game()
    
    # draw background
    screen.blit(bg, (0, 0))
    
    bird_group.draw(screen)
    bird_group.update()
    
    pipe_group.draw(screen)
    
    # draw ground (hanya bergerak jika playing)
    if playing:
        ground_scroll -= scroll_speed
        if abs(ground_scroll) > 36:
            ground_scroll = 0
    screen.blit(ground_img, (ground_scroll, 480))
    
    # check the score (hanya jika playing)
    if playing and len(pipe_group) > 0:
        if (bird_group.sprites()[0].rect.left > pipe_group.sprites()[0].rect.left and
            bird_group.sprites()[0].rect.right < pipe_group.sprites()[0].rect.right and
            pass_pipe == False):
            pass_pipe = True
            
        if pass_pipe == True:
            if bird_group.sprites()[0].rect.left > pipe_group.sprites()[0].rect.right:
                score += 1
                pass_pipe = False
    
    # Draw score (selalu ditampilkan meski tidak playing)
    score_draw.update(score)
    
    # Check collisions (hanya jika playing)
    if playing:
        if pygame.sprite.groupcollide(bird_group, pipe_group, False, False) or flappy.rect.top < 0:
            game_over = True
            playing = False  # Game berhenti saat game over
            flying = False
        
        # check if bird has hit the ground
        if flappy.rect.bottom >= 480:
            game_over = True
            flying = False
            playing = False
    
    # Generate pipes (hanya jika playing dan flying)
    if playing and flying and not game_over:
        time_now = pygame.time.get_ticks()
        if time_now - last_pipe > pipe_frequency:
            pipe_height = random.randint(0, 100)
            btm_pipe = Pipe(screen_width, int(screen_height / 2) + pipe_height, -1)
            top_pipe = Pipe(screen_width, int(screen_height / 2) + pipe_height, 1)
            pipe_group.add(btm_pipe)
            pipe_group.add(top_pipe)
            last_pipe = time_now
    
    # Update pipes (hanya jika playing)
    if playing:
        pipe_group.update()
    
    # Game Over Screen
    if game_over == True:
        if button_end.draw() == True:
            # Saat tombol gameover.png ditekan, reset game tapi tetap playing=False
            reset_game()  # Fungsi ini sudah mengatur playing=False
            last_input_time = pygame.time.get_ticks()  # Reset timer input
    
    # Start Screen (hanya jika tidak playing, tidak flying, dan tidak game_over)
    if playing == False and flying == False and game_over == False and show == False:
        if button_start.draw() == True:
            playing = True
            flying = True
            show = True
            last_input_time = pygame.time.get_ticks()  # Reset timer input
    
    # High score
    if score > high_score:
        high_score = score
        print(high_score)
    
    # Event handling
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            run = False
        
        # Input mouse untuk mulai bermain
        if event.type == pygame.MOUSEBUTTONDOWN:
            last_input_time = pygame.time.get_ticks()  # Update waktu input terakhir
            
            # Jika di start screen, mulai game
            if playing == False and flying == False and game_over == False:
                playing = True
                flying = True
            
            # Jika sudah di game over screen dan menekan selain tombol
            elif game_over == True:
                # Cek apakah klik di tombol game over sudah ditangani di atas
                pass
            
            # Jika sedang bermain, handle jump sudah di Bird.update()
            elif playing == True:
                pass
    
    pygame.display.update()

pygame.quit()