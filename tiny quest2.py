import pygame
import random
import sys
import math
import os

# Initialize pygame
pygame.init()

# Screen dimensions
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Tiny Quest - Mega Enhanced")

# Colors
SKY_BLUE = (135, 206, 235)
GREEN = (34, 139, 34)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)
BLUE = (0, 0, 255)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
PURPLE = (128, 0, 128)
ORANGE = (255, 165, 0)


# Load images (fallback to shapes if images not found)
def load_image(name, size, color=None):
    try:
        image = pygame.Surface(size)
        if color:
            image.fill(color)
        return image
    except:
        image = pygame.Surface(size)
        image.fill(color if color else WHITE)
        return image


# Player
player_size = 40
player_x = WIDTH // 2
player_y = HEIGHT - player_size - 10
player_speed = 5
player_health = 3
invincible = False
invincible_timer = 0
player_image = load_image("player.png", (player_size, player_size), BLUE)

# Coins
coins = []
coin_size = 20
coin_count = 0
coin_images = [
    load_image("coin1.png", (coin_size, coin_size), YELLOW),
    load_image("coin2.png", (coin_size, coin_size), YELLOW),
    load_image("coin3.png", (coin_size, coin_size), YELLOW)
]

# Enemies
enemies = []
enemy_size = 30
enemy_speed = 3
enemy_images = [
    load_image("enemy1.png", (enemy_size, enemy_size), RED),
    load_image("enemy2.png", (enemy_size, enemy_size), RED)
]

# Boss Enemy
boss_active = False
boss_size = 80
boss_health = 10
boss_speed = 2
boss_image = load_image("boss.png", (boss_size, boss_size), PURPLE)

# Power-ups
powerups = []
powerup_size = 25
powerup_types = ["speed", "shield", "double_points", "health", "nuke"]
powerup_images = {
    "speed": load_image("speed.png", (powerup_size, powerup_size), GREEN),
    "shield": load_image("shield.png", (powerup_size, powerup_size), (0, 255, 255)),
    "double_points": load_image("double.png", (powerup_size, powerup_size), PURPLE),
    "health": load_image("health.png", (powerup_size, powerup_size), RED),
    "nuke": load_image("nuke.png", (powerup_size, powerup_size), ORANGE)
}

# Projectiles
projectiles = []
projectile_size = 10
projectile_speed = 10
can_shoot = True
shoot_cooldown = 0
projectile_image = load_image("bullet.png", (projectile_size, projectile_size), WHITE)

# Explosions
explosions = []

# Background stars (parallax effect)
stars = []
for _ in range(100):
    stars.append({
        "x": random.randint(0, WIDTH),
        "y": random.randint(0, HEIGHT),
        "speed": random.uniform(0.1, 0.5),
        "size": random.randint(1, 3)
    })

# Game variables
clock = pygame.time.Clock()
font_large = pygame.font.SysFont(None, 72)
font_medium = pygame.font.SysFont(None, 48)
font_small = pygame.font.SysFont(None, 36)
game_over = False
game_started = False
paused = False
level = 1
score = 0
high_score = 0
time_played = 0
boss_spawn_timer = 0

# Sound effects
try:
    pygame.mixer.init()
    coin_sound = pygame.mixer.Sound("coin.wav")
    hurt_sound = pygame.mixer.Sound("hurt.wav")
    powerup_sound = pygame.mixer.Sound("powerup.wav")
    shoot_sound = pygame.mixer.Sound("shoot.wav")
    explosion_sound = pygame.mixer.Sound("explosion.wav")
    boss_spawn_sound = pygame.mixer.Sound("boss.wav")
    bg_music = pygame.mixer.Sound("music.wav")
    bg_music.play(-1)  # Loop background music
except:
    class DummySound:
        def play(self): pass


    coin_sound = hurt_sound = powerup_sound = shoot_sound = explosion_sound = boss_spawn_sound = bg_music = DummySound()


def create_coin():
    x = random.randint(0, WIDTH - coin_size)
    y = random.randint(50, HEIGHT - 100)
    value = random.choice([1, 1, 1, 2, 3, 5])  # Higher chance for 1, rare 5
    coins.append({
        "rect": pygame.Rect(x, y, coin_size, coin_size),
        "value": value,
        "image": random.choice(coin_images),
        "spin": 0
    })


def create_enemy():
    x = random.randint(0, WIDTH - enemy_size)
    y = random.randint(50, HEIGHT - 200)
    direction = random.choice([-1, 1])
    speed = enemy_speed + random.random() * level * 0.3
    enemies.append({
        "rect": pygame.Rect(x, y, enemy_size, enemy_size),
        "direction": direction,
        "speed": speed,
        "image": random.choice(enemy_images),
        "health": 1 + level // 3  # Enemies get tougher each level
    })


def create_boss():
    global boss_active, boss_spawn_timer
    boss_active = True
    boss_spawn_timer = 0
    boss_spawn_sound.play()
    return {
        "rect": pygame.Rect(WIDTH // 2 - boss_size // 2, 50, boss_size, boss_size),
        "direction": 1,
        "health": boss_health + level * 2,  # Boss gets stronger each level
        "image": boss_image,
        "attack_timer": 0,
        "projectiles": []
    }


def create_powerup(x=None, y=None):
    if random.random() < 0.15:  # 15% chance to spawn a powerup
        if x is None:
            x = random.randint(0, WIDTH - powerup_size)
        if y is None:
            y = random.randint(50, HEIGHT - 100)

        # Weighted random choice (health is rarer)
        powerup_type = random.choices(
            ["speed", "shield", "double_points", "health", "nuke"],
            weights=[30, 30, 20, 15, 5],  # 5% chance for nuke
            k=1
        )[0]

        powerups.append({
            "rect": pygame.Rect(x, y, powerup_size, powerup_size),
            "type": powerup_type,
            "timer": 300,  # 5 seconds at 60 FPS
            "image": powerup_images[powerup_type]
        })


def shoot_projectile(x, y, direction=-1, is_boss=False):
    if not is_boss or can_shoot:
        proj = {
            "rect": pygame.Rect(x, y, projectile_size, projectile_size),
            "direction": direction,
            "is_boss": is_boss,
            "image": projectile_image
        }
        if is_boss:
            boss["projectiles"].append(proj)
        else:
            projectiles.append(proj)
            shoot_sound.play()
        return True
    return False


def create_explosion(x, y, size):
    explosions.append({
        "x": x,
        "y": y,
        "size": size,
        "timer": 30,  # 0.5 seconds at 60 FPS
        "max_size": size * 3
    })
    explosion_sound.play()


def draw_health_bar(x, y, width, height, value, max_value):
    ratio = value / max_value
    pygame.draw.rect(screen, RED, (x, y, width, height))
    pygame.draw.rect(screen, GREEN, (x, y, width * ratio, height))


def draw_text_with_outline(text, font, color, outline_color, x, y):
    # Render outline
    for dx, dy in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
        text_surface = font.render(text, True, outline_color)
        screen.blit(text_surface, (x + dx, y + dy))
    # Render main text
    text_surface = font.render(text, True, color)
    screen.blit(text_surface, (x, y))


def init_game():
    global coins, enemies, powerups, projectiles, player_health, invincible, invincible_timer
    global coin_count, score, level, game_over, game_started, boss, boss_active, boss_spawn_timer
    global time_played, paused

    coins = []
    enemies = []
    powerups = []
    projectiles = []
    explosions = []

    for _ in range(5 + level):
        create_coin()

    for _ in range(3 + level // 2):
        create_enemy()

    player_health = 3
    invincible = False
    invincible_timer = 0
    game_over = False
    boss_active = False
    boss_spawn_timer = random.randint(500, 1000)  # Boss appears after 8-16 seconds
    time_played = 0
    paused = False


# Initialize game
boss = None
init_game()
running = True
while running:
    # Handle events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r and (game_over or not game_started):
                init_game()
                game_started = True
            if event.key == pygame.K_p and game_started and not game_over:
                paused = not paused
            if event.key == pygame.K_SPACE and not game_over and game_started and not paused:
                shoot_projectile(player_x + player_size // 2 - projectile_size // 2, player_y)
            if event.key == pygame.K_ESCAPE:
                running = False

    if not game_started or game_over or paused:
        # Only check for restart when game isn't running
        pygame.display.flip()
        clock.tick(60)
        continue

    # Game logic
    time_played += 1

    # Spawn boss if timer reaches 0
    if not boss_active and boss_spawn_timer > 0:
        boss_spawn_timer -= 1
        if boss_spawn_timer <= 0:
            boss = create_boss()

    # Player movement
    keys = pygame.key.get_pressed()
    if keys[pygame.K_LEFT] and player_x > 0:
        player_x -= player_speed
    if keys[pygame.K_RIGHT] and player_x < WIDTH - player_size:
        player_x += player_speed
    if keys[pygame.K_UP] and player_y > 0:
        player_y -= player_speed
    if keys[pygame.K_DOWN] and player_y < HEIGHT - player_size:
        player_y += player_speed

    player_rect = pygame.Rect(player_x, player_y, player_size, player_size)

    # Check coin collection
    for coin in coins[:]:
        coin["spin"] = (coin["spin"] + 2) % 360  # Rotate coin

        if player_rect.colliderect(coin["rect"]):
            coins.remove(coin)
            coin_value = coin["value"]
            if "double_points" in [p["type"] for p in powerups if p["type"] == "double_points"]:
                coin_value *= 2
            coin_count += coin_value
            score += coin_value * 10
            coin_sound.play()
            create_coin()

            # Random events after collecting coin
            if random.random() < 0.3:  # 30% chance to spawn new enemy
                create_enemy()
            if random.random() < 0.15:  # 15% chance to spawn powerup
                create_powerup()

            # Level progression
            if coin_count >= level * 10:
                level += 1
                for _ in range(2):
                    create_enemy()

    # Enemy movement and collision
    for enemy in enemies[:]:
        enemy["rect"].x += enemy["speed"] * enemy["direction"]

        # Bounce off walls
        if enemy["rect"].left <= 0 or enemy["rect"].right >= WIDTH:
            enemy["direction"] *= -1

        # Check collision with player
        if player_rect.colliderect(enemy["rect"]) and not invincible:
            player_health -= 1
            hurt_sound.play()
            invincible = True
            invincible_timer = 120  # 2 seconds of invincibility
            create_explosion(player_x + player_size // 2, player_y + player_size // 2, 20)
            if player_health <= 0:
                game_over = True
                if score > high_score:
                    high_score = score

    # Boss logic
    if boss_active:
        # Boss movement
        boss["rect"].x += boss_speed * boss["direction"]
        if boss["rect"].left <= 0 or boss["rect"].right >= WIDTH:
            boss["direction"] *= -1

        # Boss attacks
        boss["attack_timer"] -= 1
        if boss["attack_timer"] <= 0:
            for i in range(3):  # Shoot 3 projectiles
                shoot_projectile(
                    boss["rect"].x + boss_size // 2 - projectile_size // 2,
                    boss["rect"].y + boss_size,
                    1,  # Downward direction
                    True  # Boss projectile
                )
            boss["attack_timer"] = 120  # Attack every 2 seconds

        # Check collision with player
        if player_rect.colliderect(boss["rect"]) and not invincible:
            player_health -= 2  # Boss hits harder
            hurt_sound.play()
            invincible = True
            invincible_timer = 120
            create_explosion(player_x + player_size // 2, player_y + player_size // 2, 30)
            if player_health <= 0:
                game_over = True
                if score > high_score:
                    high_score = score

        # Check boss projectiles
        for proj in boss["projectiles"][:]:
            proj["rect"].y += projectile_speed * proj["direction"]
            if proj["rect"].colliderect(player_rect) and not invincible:
                player_health -= 1
                hurt_sound.play()
                invincible = True
                invincible_timer = 90  # 1.5 seconds
                boss["projectiles"].remove(proj)
                create_explosion(proj["rect"].x, proj["rect"].y, 15)
                if player_health <= 0:
                    game_over = True
                    if score > high_score:
                        high_score = score

    # Power-up handling
    for powerup in powerups[:]:
        powerup["timer"] -= 1
        if powerup["timer"] <= 0:
            powerups.remove(powerup)
        elif player_rect.colliderect(powerup["rect"]):
            powerup_sound.play()
            if powerup["type"] == "speed":
                player_speed += 2
            elif powerup["type"] == "shield":
                invincible = True
                invincible_timer = 180  # 3 seconds
            elif powerup["type"] == "double_points":
                pass  # Already handled in coin collection
            elif powerup["type"] == "health":
                player_health = min(5, player_health + 1)  # Max 5 health
            elif powerup["type"] == "nuke":
                # Destroy all enemies on screen
                for enemy in enemies[:]:
                    create_explosion(enemy["rect"].x + enemy_size // 2, enemy["rect"].y + enemy_size // 2, 40)
                    enemies.remove(enemy)
                    score += 50
                if boss_active:
                    boss["health"] -= 5  # Nuke does 5 damage to boss
                    create_explosion(boss["rect"].x + boss_size // 2, boss["rect"].y + boss_size // 2, 60)
                    if boss["health"] <= 0:
                        score += 500
                        boss_active = False
                        create_explosion(boss["rect"].x + boss_size // 2, boss["rect"].y + boss_size // 2, 80)
                        boss = None

            powerups.remove(powerup)

    # Projectile handling
    if shoot_cooldown > 0:
        shoot_cooldown -= 1
    else:
        can_shoot = True

    for projectile in projectiles[:]:
        projectile["rect"].y += projectile_speed * projectile["direction"]
        if projectile["rect"].bottom < 0 or projectile["rect"].top > HEIGHT:
            projectiles.remove(projectile)
            continue

        # Check collision with enemies
        for enemy in enemies[:]:
            if projectile["rect"].colliderect(enemy["rect"]):
                enemy["health"] -= 1
                if enemy["health"] <= 0:
                    enemies.remove(enemy)
                    score += 50
                    create_powerup(enemy["rect"].x, enemy["rect"].y)  # Drop powerup when enemy dies
                    create_explosion(enemy["rect"].x + enemy_size // 2, enemy["rect"].y + enemy_size // 2, 25)
                if projectile in projectiles:
                    projectiles.remove(projectile)
                break

        # Check collision with boss
        if boss_active and projectile["rect"].colliderect(boss["rect"]):
            boss["health"] -= 1
            create_explosion(projectile["rect"].x, projectile["rect"].y, 20)
            if boss["health"] <= 0:
                score += 1000
                boss_active = False
                create_explosion(boss["rect"].x + boss_size // 2, boss["rect"].y + boss_size // 2, 80)
                boss = None
            if projectile in projectiles:
                projectiles.remove(projectile)

    # Invincibility timer
    if invincible:
        invincible_timer -= 1
        if invincible_timer <= 0:
            invincible = False
            player_speed = max(5, player_speed - 2)  # Reset speed but don't go below base speed

    # Explosion animations
    for explosion in explosions[:]:
        explosion["timer"] -= 1
        if explosion["timer"] <= 0:
            explosions.remove(explosion)

    # Drawing
    # Draw starry background with parallax effect
    screen.fill(BLACK)
    for star in stars:
        pygame.draw.circle(screen, WHITE,
                           (int(star["x"]), int(star["y"] + time_played * star["speed"]) % HEIGHT),
                           star["size"])

    # Draw ground
    pygame.draw.rect(screen, GREEN, (0, HEIGHT - 50, WIDTH, 50))

    # Draw coins with spinning animation
    for coin in coins:
        rotated_coin = pygame.transform.rotate(coin["image"], coin["spin"])
        new_rect = rotated_coin.get_rect(center=coin["rect"].center)
        screen.blit(rotated_coin, new_rect.topleft)

    # Draw enemies
    for enemy in enemies:
        screen.blit(enemy["image"], enemy["rect"].topleft)

    # Draw boss
    if boss_active:
        screen.blit(boss["image"], boss["rect"].topleft)
        # Draw boss health bar
        draw_health_bar(boss["rect"].x, boss["rect"].y - 20, boss_size, 10, boss["health"], boss_health + level * 2)

    # Draw power-ups
    for powerup in powerups:
        screen.blit(powerup["image"], powerup["rect"].topleft)

    # Draw projectiles
    for projectile in projectiles:
        screen.blit(projectile["image"], projectile["rect"].topleft)

    # Draw boss projectiles
    if boss_active:
        for proj in boss["projectiles"]:
            screen.blit(proj["image"], proj["rect"].topleft)

    # Draw explosions
    for explosion in explosions:
        size = explosion["size"] + (explosion["max_size"] - explosion["size"]) * (1 - explosion["timer"] / 30)
        pygame.draw.circle(screen, ORANGE, (explosion["x"], explosion["y"]), int(size))
        pygame.draw.circle(screen, YELLOW, (explosion["x"], explosion["y"]), int(size * 0.7))
        pygame.draw.circle(screen, WHITE, (explosion["x"], explosion["y"]), int(size * 0.3))

    # Draw player with invincibility flash
    if not invincible or (invincible and invincible_timer % 10 < 5):  # Flash when invincible
        screen.blit(player_image, (player_x, player_y))

    # Draw UI
    # Health display
    for i in range(player_health):
        pygame.draw.rect(screen, RED, (10 + i * 30, 10, 25, 25))

    # Score and level
    draw_text_with_outline(f"Score: {score}", font_small, WHITE, BLACK, 10, 50)
    draw_text_with_outline(f"Level: {level}", font_small, WHITE, BLACK, 10, 90)

    # Power-up indicators
    if "double_points" in [p["type"] for p in powerups if p["type"] == "double_points"]:
        draw_text_with_outline("2x POINTS!", font_small, YELLOW, BLACK, WIDTH - 150, 10)
    if invincible:
        draw_text_with_outline("INVINCIBLE!", font_small, (0, 255, 255), BLACK, WIDTH - 150, 40)
    if player_speed > 5:
        draw_text_with_outline("SPEED BOOST!", font_small, GREEN, BLACK, WIDTH - 150, 70)

    # Boss warning
    if boss_active:
        draw_text_with_outline("BOSS BATTLE!", font_medium, RED, BLACK, WIDTH // 2 - 100, 10)
    elif boss_spawn_timer < 180 and boss_spawn_timer > 0:  # 3 second warning
        if boss_spawn_timer % 20 < 10:  # Blinking effect
            draw_text_with_outline("BOSS INCOMING!", font_medium, ORANGE, BLACK, WIDTH // 2 - 120, 10)

    # Game over or start screen
    if not game_started:
        # Title screen
        draw_text_with_outline("TINY QUEST", font_large, YELLOW, BLACK, WIDTH // 2 - 150, HEIGHT // 2 - 150)
        draw_text_with_outline("MEGA ENHANCED EDITION", font_medium, WHITE, BLACK, WIDTH // 2 - 200, HEIGHT // 2 - 80)
        draw_text_with_outline("Press R to Start", font_medium, WHITE, BLACK, WIDTH // 2 - 120, HEIGHT // 2)

        # Controls
        controls = [
            "Arrow Keys: Move",
            "Space: Shoot",
            "P: Pause Game",
            "Collect coins, avoid enemies!",
            "Defeat the boss for huge points!"
        ]
        for i, control in enumerate(controls):
            draw_text_with_outline(control, font_small, WHITE, BLACK,
                                   WIDTH // 2 - 150, HEIGHT // 2 + 60 + i * 30)

        # High score
        if high_score > 0:
            draw_text_with_outline(f"High Score: {high_score}", font_medium, YELLOW, BLACK,
                                   WIDTH // 2 - 120, HEIGHT // 2 + 180)
    elif game_over:
        # Game over screen
        draw_text_with_outline("GAME OVER", font_large, RED, BLACK, WIDTH // 2 - 150, HEIGHT // 2 - 100)
        draw_text_with_outline(f"Score: {score}", font_medium, WHITE, BLACK, WIDTH // 2 - 80, HEIGHT // 2)
        draw_text_with_outline(f"High Score: {high_score}", font_medium, YELLOW, BLACK, WIDTH // 2 - 120,
                               HEIGHT // 2 + 50)
        draw_text_with_outline("Press R to restart", font_medium, WHITE, BLACK, WIDTH // 2 - 140, HEIGHT // 2 + 120)
    elif paused:
        # Pause screen
        pygame.draw.rect(screen, (0, 0, 0, 150), (0, 0, WIDTH, HEIGHT))
        draw_text_with_outline("PAUSED", font_large, WHITE, BLACK, WIDTH // 2 - 100, HEIGHT // 2 - 50)
        draw_text_with_outline("Press P to continue", font_medium, WHITE, BLACK, WIDTH // 2 - 140, HEIGHT // 2 + 30)

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()