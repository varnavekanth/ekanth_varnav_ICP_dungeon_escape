# import the pygame module so that we can use it within our code
import pygame as pg
# import everything from settings so we can use that in our code here
from settings import *
# from the submodule sprite in pygame, import the Sprite class
from pygame.sprite import Sprite
# import everything from utils so we can use that in our code here
from utils import *
# import path from os so we can use it in our code here
from os import path
# import randint from random so we can use it in our code here
from random import randint
# create a shortcut for pygame's vector class we can use it in our code here
vec = pg.math.Vector2

# check whether the first sprite's hit rect collides with second sprites hit rect
def collide_hit_rect(one, two):
    return one.hit_rect.colliderect(two.rect)

# check whether the player touches a portal's hitbox
def collide_portal(player, portal):
    return player.hit_rect.colliderect(portal.hit_rect)

def collide_with_walls(sprite, group, dir):
    # keep track of whether the sprite has landed on a wall
    landed = False
    # check for x collision
    if dir == 'x':
        # checking to see if we've collided with hitrects
        hits = pg.sprite.spritecollide(sprite, group, False, collide_hit_rect)
        if hits:
            # check if the player is running into the side of a wall
            if isinstance(sprite, Player):
                if ((sprite.vel.x >0 and hits[0].rect.centerx > sprite.hit_rect.centerx)
                    or (sprite.vel.x < 0 and hits[0].rect.centerx < sprite.hit_rect.centerx)):
                    sprite.collide_with_stuff(hits[0])
            # check to see if we're to the left of the wall
            if hits[0].rect.centerx > sprite.hit_rect.centerx:
                # reposition the player sprite to the left side of the wall
                sprite.pos.x = hits[0].rect.left - sprite.hit_rect.width / 2
            # check to see if we're to the right of the wall
            if hits[0].rect.centerx < sprite.hit_rect.centerx:
                # reposition the player sprite to the right side of the wall
                sprite.pos.x = hits[0].rect.right + sprite.hit_rect.width / 2
            sprite.vel.x = 0
            sprite.hit_rect.centerx = sprite.pos.x
    # check for y collision
    if dir == 'y':
        # checking to see if we've collided with hitrects
        hits = pg.sprite.spritecollide(sprite, group, False, collide_hit_rect)
        if hits:
            # check to see if we're above the wall
            if hits[0].rect.centery > sprite.hit_rect.centery:
                # check to see if the sprite is landing
                if sprite.vel.y > 0:
                    landed = True
                    # crack the wall only if the player landed after jumping
                    if isinstance(sprite, Player) and sprite.jumping:
                        sprite.collide_with_stuff(hits[0])
                # reposition the player sprite to the top of the wall
                sprite.pos.y = hits[0].rect.top - sprite.hit_rect.height / 2
            # check to see if we're below the wall
            if hits[0].rect.centery < sprite.hit_rect.centery:
                # crack the wall if the player jumps into it from below
                if isinstance(sprite, Player) and sprite.vel.y < 0:
                    sprite.collide_with_stuff(hits[0])
                # reposition the player sprite to the bottom of the wall
                sprite.pos.y = hits[0].rect.bottom + sprite.hit_rect.height / 2
            sprite.vel.y = 0
            sprite.hit_rect.centery = sprite.pos.y
    # return whether the sprite has landed on a wall
    return landed

class Player(Sprite):
    def __init__(self, game, x, y, player_number=1):
        # initializes the sprite at an x and y with different attributes
        # add the player to the all sprites group
        self.groups = game.all_sprites
        Sprite.__init__(self, self.groups)
        self.game = game
        # keep track of which player this sprite represents
        self.player_number = player_number
        # keep track of whether the player has reached the exit portal
        self.finished = False
        # keep track of whether the player has lost all their hearts
        self.incomplete = False
        # keep track of the player's remaining health
        self.health = PLAYER_MAX_HEALTH
        # keep track of the spike slowdown and impact delay
        self.slowdown_until = 0
        self.impact_start = None
        # keep track of the player's damage flash animation
        self.damage_flash_start = None
        # keep track of the player's level score calculation
        self.base_score = 0
        self.coin_multiplier = 1
        self.level_score = 0
        # keep track of the player's individual timer
        self.timer_started = False
        self.elapsed_time = 0
        # keep track of the timer and coin milestone animations
        self.timer_flash_start = None
        self.coin_flash_start = None
        # load the player's animation frames
        self.spritesheet = self.game.player_sheet
        self.load_images()
        # make the player face right when spawning
        self.facing = "right"
        self.image = self.right_frames[0]
        # create the regular, physical, and damage hitboxes
        self.rect = self.image.get_rect()
        self.hit_rect = PLAYER_HIT_RECT.copy()
        self.damage_rect = PLAYER_DAMAGE_RECT.copy()
        # set the starting velocity and position of the player
        self.vel = vec(0,0)
        self.acc = vec(0,0)
        # position the player in the center of the spawn tile
        self.pos = vec(x*TILESIZE + TILESIZE/2, y*TILESIZE + TILESIZE/2)
        # make the player's rectangles match its starting position
        self.hit_rect.center = self.pos
        self.rect.center = self.pos
        self.damage_rect.center = self.hit_rect.center
        # remember the player's most recent safe position and facing direction
        self.safe_pos = self.pos.copy()
        self.safe_facing = self.facing
        # set up the variables used for player animation
        self.current_frame = 0
        self.dir = "none"
        self.movement_pressed = False
        # keep track of how long the player has been without movement input
        self.idle_time = 0
        # keep track of the time spent playing the idle animation
        self.animation_time = 0
        self.idle_animating = False
        # keep track of whether the player is standing on a wall
        self.grounded = False
        # keep track of how many coins the player collects
        self.coins = 0
        # set the jumping status detector to false
        self.jumping = False
        # keep track of whether the jump key is being held
        self.jump_key_held = False
        print("player initialized...")

    def update_timer(self):
        # stop updating the timer once the player is finished or incomplete
        if self.finished or self.incomplete:
            return
        # start the timer when a movement key is first pressed
        if not self.timer_started:
            if self.movement_pressed:
                self.timer_started = True
            return
        # save the previous time before advancing the timer
        old_time = self.elapsed_time
        self.elapsed_time += self.game.animation_dt
        # check whether the timer crossed a milestone
        milestone = TIMER_MILESTONE * 1000
        if self.elapsed_time // milestone > old_time // milestone:
            self.timer_flash_start = self.game.active_time
    
    def is_slowed(self):
        # check whether the player's slowdown is still active
        return self.game.active_time < self.slowdown_until
    
    def get_keys(self):
        # reset the player's direction before checking which keys are pressed
        self.dir = "none"
        # check to see which keys are being pressed
        keys = pg.key.get_pressed()
        # allow both control sets in single player mode
        if self.game.player_count == 1:
            left_pressed = keys[pg.K_LEFT] or keys[pg.K_a]
            right_pressed = keys[pg.K_RIGHT] or keys[pg.K_d]
            jump_pressed = keys[pg.K_UP] or keys[pg.K_w]
        # use the arrow keys for player 1 in two player mode
        elif self.player_number == 1:
            left_pressed = keys[pg.K_LEFT]
            right_pressed = keys[pg.K_RIGHT]
            jump_pressed = keys[pg.K_UP]
        # use WASD for player 2 in two player mode
        else:
            left_pressed = keys[pg.K_a]
            right_pressed = keys[pg.K_d]
            jump_pressed = keys[pg.K_w]
        # check whether any movement key is being held
        self.movement_pressed = left_pressed or right_pressed or jump_pressed
        # move the player left/right and update the facing direction
        if left_pressed:
            self.dir = "left"
            self.facing = "left"
            self.acc.x = -PLAYER_ACC
        if right_pressed:
            self.dir = "right"
            self.facing = "right"
            self.acc.x = PLAYER_ACC
        # only jump when the key is first pressed
        if jump_pressed and not self.jump_key_held:
            self.jump()
        # keep track of whether the jump key is still being held
        self.jump_key_held = jump_pressed
        # reduce horizontal acceleration in air
        if self.jumping:
            self.acc.x *= 0.7071
        # reduce horizontal acceleration while slowed
        if self.is_slowed():
            self.acc.x *= SPIKE_ACC_MULTIPLIER

    def collide_with_stuff(self, wall):
        # change the wall's image if it has not already been hit
        if not wall.hit:
            wall.image = wall.hit_image
            wall.hit = True
            self.game.collide_snd.play()

    def jump(self):
        # check if player is standing on top of a wall
        for wall in self.game.all_walls:
            # check if player is horizontally above the wall
            if (self.hit_rect.right > wall.rect.left and
                self.hit_rect.left < wall.rect.right):
                # check if player's feet are touching wall's top
                distance = wall.rect.top - self.hit_rect.bottom
                if -1 <= distance <= 3 and not self.jumping:
                    # jump and play the sound
                    self.game.jump_sound.play()
                    self.jumping = True
                    #reduce sideways velocity when starting a jump
                    self.vel.x *= 0.7071
                    self.vel.y = -PLAYER_JUMP
                    break

    # not using is_jumping() bc it could mistakenly reset jump state from side collisions
    def is_jumping(self):
        # check to see if player is falling
        if self.vel.y > 0:
            # check to see if the player has collided with a wall
            hits = pg.sprite.spritecollide(self, self.game.all_walls, False)
            # reset the jumping variable if a collision is detected
            if hits:
                self.jumping = False

    def is_damage_flashing(self):
        # check whether the damage animation has started
        if self.damage_flash_start is None:
            return False
        # calculate how long the player has been flashing
        elapsed = self.game.active_time - self.damage_flash_start
        # determine the current part of the flashing animation
        interval = int(elapsed // DAMAGE_FLASH_INTERVAL)
        # alternate between the damage tint and the regular appearance
        return interval < DAMAGE_FLASH_COUNT * 2 and interval % 2 == 0

    def get_animation_frames(self):
        # choose the frames based on the player's current state
        if self.is_slowed():
            if self.is_damage_flashing():
                if self.facing == "right":
                    return self.damage_right_frames
                else:
                    return self.damage_left_frames
            else:
                if self.facing == "right":
                    return self.slowed_right_frames
                else:
                    return self.slowed_left_frames
        # use the normal frames when the player has recovered
        if self.facing == "right":
            return self.right_frames
        else:
            return self.left_frames
    
    def animate_statue(self):
        # flash orange before becoming a permanent statue
        if self.is_damage_flashing():
            if self.facing == "right":
                self.image = self.damage_right_frames[0]
            else:
                self.image = self.damage_left_frames[0]
        # use the permanent dark gray statue frame
        else:
            if self.facing == "right":
                self.image = self.statue_right
            else:
                self.image = self.statue_left
    
    def animate(self):
        # get the elapsed animation time
        elapsed = self.game.animation_dt
        # choose the animation frames based on direction and damage effects
        frames = self.get_animation_frames()
        # reset the idle timer whenever a movement key is pressed
        if self.movement_pressed:
            self.idle_time = 0
        else:
            self.idle_time += elapsed
        # check whether the player can begin the idle animation
        if (self.movement_pressed or
            self.idle_time < PLAYER_IDLE_DELAY or
            not self.grounded or
            self.vel.x != 0 or
            self.vel.y != 0):
            # use the default frame while moving, jumping, or waiting
            self.current_frame = 0
            self.animation_time = 0
            self.idle_animating = False
        else:
            # start the idle animation from its default frame
            if not self.idle_animating:
                self.idle_animating = True
                self.current_frame = 0
                self.animation_time = 0
            else:
                # keep track of the time spent on the current frame
                self.animation_time += elapsed
                # calculate the duration of each animation frame
                frame_duration = 1000 / PLAYER_ANIMATION_FPS
                # advance to the next frame when enough time has passed
                while self.animation_time >= frame_duration:
                    self.animation_time -= frame_duration
                    self.current_frame = (self.current_frame + 1) % len(frames)
        # display the correct animation frame
        self.image = frames[self.current_frame]

    def tint_image(self, image, color, strength):
        # create a copy so the original sprite is not modified
        tinted = image.copy()
        # go through every pixel in the image
        for y in range(image.get_height()):
            for x in range(image.get_width()):
                pixel = image.get_at((x, y))
                # only tint visible pixels
                if pixel.a > 0:
                    # blend the original pixel with the tint color
                    red = int(pixel.r * (1 - strength) + color[0] * strength)
                    green = int(pixel.g * (1 - strength) + color[1] * strength)
                    blue = int(pixel.b * (1 - strength) + color[2] * strength)
                    # preserve the original pixel's transparency
                    tinted.set_at((x, y), (red, green, blue, pixel.a))
        return tinted
    
    # load the different frames used for the player's animation
    def load_images(self):
        # choose the correct set of frames for each player
        if self.player_number == 1:
            start_x = 0
        else:
            start_x = 192
        # load the frames facing right
        right_default = self.spritesheet.get_image(start_x, 0, TILESIZE, TILESIZE)
        right_crouch = self.spritesheet.get_image(start_x + 32, 0, TILESIZE, TILESIZE)
        right_tall = self.spritesheet.get_image(start_x + 64, 0, TILESIZE, TILESIZE)
        # load the frames facing left
        left_default = self.spritesheet.get_image(start_x + 96, 0, TILESIZE, TILESIZE)
        left_crouch = self.spritesheet.get_image(start_x + 128, 0, TILESIZE, TILESIZE)
        left_tall = self.spritesheet.get_image(start_x + 160, 0, TILESIZE, TILESIZE)
        # arrange the frames in the order of the idle animation
        self.right_frames = [
            right_default,
            right_crouch,
            right_default,
            right_tall
        ]
        self.left_frames = [
            left_default,
            left_crouch,
            left_default,
            left_tall
        ]
        # create the orange damage animation frames
        self.damage_right_frames = [self.tint_image(frame, DAMAGE_TINT, DAMAGE_TINT_STRENGTH) for frame in self.right_frames]
        self.damage_left_frames = [self.tint_image(frame, DAMAGE_TINT, DAMAGE_TINT_STRENGTH) for frame in self.left_frames]
        # create the gray slowdown animation frames
        self.slowed_right_frames = [self.tint_image(frame, SLOWDOWN_TINT, SLOWDOWN_TINT_STRENGTH) for frame in self.right_frames]
        self.slowed_left_frames = [self.tint_image(frame, SLOWDOWN_TINT, SLOWDOWN_TINT_STRENGTH) for frame in self.left_frames]
        # create the default statue frames
        self.statue_right = self.tint_image(self.right_frames[0], STATUE_TINT, STATUE_TINT_STRENGTH)
        self.statue_left = self.tint_image(self.left_frames[0], STATUE_TINT, STATUE_TINT_STRENGTH)

    def collect_coins(self):
        # prevent players from collecting coins after finishing the level
        if not self.finished and not self.incomplete:
            # check to see if the player has collided with a coin
            hits = pg.sprite.spritecollide(self, self.game.all_coins, True)
            if hits:
                # create particles at the coin's position
                for i in range(10):
                    p = Particle(self.game, hits[0].rect.centerx, hits[0].rect.centery)
                # save the previous coin count before adding the collected coins
                old_coins = self.coins
                self.coins += len(hits)
                # check whether the player crossed a coin milestone
                if self.coins // COIN_MILESTONE > old_coins // COIN_MILESTONE:
                    self.coin_flash_start = self.game.active_time
                self.game.pickup_snd.play()

    def calculate_level_score(self):
        # convert the player's completion time into seconds
        seconds = self.elapsed_time / 1000
        # apply the time penalty if the player is incomplete
        if self.incomplete:
            seconds += INCOMPLETE_TIME_PENALTY
        # calculate the base score using the player's time
        self.base_score = BASE_SCORE / (seconds + TIME_OFFSET)
        # increase the multiplier based on the coins collected
        self.coin_multiplier = 1 + COIN_MULTIPLIER * self.coins
        # calculate the player's score before rounding
        score = self.base_score * self.coin_multiplier
        # apply the additional incomplete score penalty
        if self.incomplete:
            score *= 1 - INCOMPLETE_SCORE_PENALTY
        # round down the player's final level score
        self.level_score = int(score)
        # add the earned level score to the player's total score
        if self.player_number == 1:
            self.game.score += self.level_score
        else:
            self.game.score2 += self.level_score
    
    def save_safe_position(self):
        # only save positions while the player is grounded and still playing
        if not self.grounded or self.finished or self.incomplete:
            return
        # make sure the player is not overlapping any walls
        if pg.sprite.spritecollide(self, self.game.all_walls, False, collide_hit_rect):
            return
        # create a larger rectangle to check for nearby spikes
        clearance_rect = self.damage_rect.inflate(SPIKE_SAFE_CLEARANCE * 2, SPIKE_SAFE_CLEARANCE * 2)
        # do not save positions that are too close to spikes
        for spike in self.game.all_spikes:
            if spike.touches_rect(clearance_rect):
                return
        # save the player's current position and facing direction
        self.safe_pos = self.pos.copy()
        self.safe_facing = self.facing

    def teleport_to_safe_position(self):
        # restore the player's most recent safe position
        self.pos = self.safe_pos.copy()
        # reset all velocity and acceleration
        self.vel = vec(0, 0)
        self.acc = vec(0, 0)
        # restore the player's previous facing direction
        self.facing = self.safe_facing
        self.dir = "none"
        # synchronize all of the player's rectangles
        self.hit_rect.center = self.pos
        self.rect.center = self.hit_rect.center
        self.damage_rect.center = self.hit_rect.center
        # reset the player's jumping and grounded states
        self.jumping = False
        self.grounded = True
        # reset the player's idle animation
        self.current_frame = 0
        self.animation_time = 0
        self.idle_time = 0
        self.idle_animating = False

    def become_incomplete(self, spike):
        # mark the player as incomplete
        self.incomplete = True
        self.health = 0
        # stop all movement and reset temporary damage effects
        self.vel = vec(0, 0)
        self.acc = vec(0, 0)
        self.impact_start = None
        self.slowdown_until = 0
        # reset movement and animation variables
        self.dir = "none"
        self.movement_pressed = False
        self.jumping = False
        self.current_frame = 0
        # freeze the player in their default animation frame
        if self.facing == "right":
            self.image = self.right_frames[0]
        else:
            self.image = self.left_frames[0]
        # remember the spike that caused the incomplete
        self.game.last_exit_rect = spike.rect.copy()
        # calculate and award the incomplete player's score
        self.calculate_level_score()
    
    def check_spikes(self):
        # prevent finished and incomplete players from being affected
        if self.finished or self.incomplete:
            return False
        # check whether the player is touching any spikes
        for spike in self.game.all_spikes:
            if spike.touches_rect(self.damage_rect):
                # restart the damage flash animation
                self.damage_flash_start = self.game.active_time
                # choose the particle color based on the player
                if self.player_number == 1:
                    color = PLAYER1_COLOR
                else:
                    color = PLAYER2_COLOR
                # create particles at the player's collision position
                for i in range(10):
                    Particle(self.game, self.rect.centerx, self.rect.centery, color)
                # only remove health if the player is vulnerable
                if not self.is_slowed():
                    self.health -= 1
                    # mark the player as incomplete if no hearts remain
                    if self.health <= 0:
                        self.become_incomplete(spike)
                        return True
                    # begin the slowdown and immunity period
                    self.slowdown_until = (self.game.active_time + SPIKE_SLOWDOWN_DURATION)
                # begin the impact freeze before teleporting
                self.impact_start = self.game.active_time
                # stop all movement at the collision position
                self.vel = vec(0, 0)
                self.acc = vec(0, 0)
                return True
        # report that no spike collision occurred
        return False

    def update_impact(self):
        # check how long the player has been frozen
        elapsed = self.game.active_time - self.impact_start
        # keep the player's timer running during the impact freeze
        self.update_timer()
        # teleport once the impact delay has ended
        if elapsed >= SPIKE_IMPACT_DELAY:
            self.teleport_to_safe_position()
            self.impact_start = None
        # update the player's appearance
        self.animate()
    
    def check_portal(self):
        # only check portal collisions for active players
        if not self.finished and not self.incomplete:
            hits = pg.sprite.spritecollide(self, self.game.all_portals, False, collide_portal)
            # mark the player as finished if they reach the exit portal
            if hits:
                self.finished = True
                # clear any remaining spike damage effects
                self.slowdown_until = 0
                self.damage_flash_start = None
                # remember which exit portal the player reached
                self.game.last_exit_rect = hits[0].rect.copy()
                # calculate and award the player's level score
                self.calculate_level_score()
    
    def update(self):
        # animate incomplete players without allowing movement
        if self.incomplete:
            self.animate_statue()
            return
        # handle the impact freeze before normal movement
        if self.impact_start is not None:
            self.update_impact()
            return
        # reset acceleration and apply gravity
        self.acc = vec(0,PLAYER_GRAV)
        # check which keys are being pressed
        self.get_keys()
        # update the player's individual timer
        self.update_timer()
        # apply stronger ground friction for quick stops and
        # weaker air friction to preserve momentum during jumps
        if self.jumping:
            self.acc.x += self.vel.x * -0.04
        else:
            self.acc.x += self.vel.x * PLAYER_FRIC
        # apply separate vertical friction so changing ground friction doesn't affect jump height
        self.acc.y += self.vel.y * -0.12
        # update the player's velocity based on acceleration
        self.vel += self.acc
        # determine the player's current maximum horizontal speed
        max_speed = PLAYER_MAX_SPEED
        # reduce maximum speed while slowed
        if self.is_slowed():
            max_speed *= SPIKE_SPEED_MULTIPLIER
        # limit horizontal speed without affecting vertical movement
        self.vel.x = max(-max_speed, min(self.vel.x, max_speed))
        # stop very small velocities so the player doesn't keep drifting
        if abs(self.vel.x) < 0.1:
            self.vel.x = 0
        if abs(self.vel.y) < 0.1:
            self.vel.y = 0
        # update the player's position based on velocity and acceleration
        self.rect.center = self.pos
        self.pos += self.vel
        # check for collisions in the x direction
        self.hit_rect.centerx = self.pos.x
        collide_with_walls(self, self.game.all_walls, 'x')
        # check for collisions in the y direction
        self.hit_rect.centery = self.pos.y
        # check whether the player has landed on a wall
        self.grounded = collide_with_walls(self, self.game.all_walls, 'y')
        # reset jumping if the player is standing on the ground
        if self.grounded:
            self.jumping = False
        # synchronize the player's sprite and damage hitbox
        self.rect.center = self.hit_rect.center
        self.damage_rect.center = self.hit_rect.center
        # check whether the player has collected any coins
        self.collect_coins()
        # check for spike collisions before checking portals
        hit_spike = self.check_spikes()
        # only check portals and save positions if no spike was hit
        if not hit_spike:
            self.check_portal()
            self.save_safe_position()
        # update the player's appearance after movement and collisions
        if self.incomplete:
            self.animate_statue()
        else:
            self.animate()

# determine which normal and cracked textures a wall should use
def get_wall_images(game, map_data, x, y):
    # check whether the wall has an exposed upper surface
    is_path = False
    if y > 0:
        tile_above = map_data[y - 1][x]
        if tile_above in ('.', 'C', 'P', 'E') or tile_above in SPIKE_TYPES:
            is_path = True
    # randomly determine whether the wall should have moss
    mossy = randint(1, 100) <= MOSS_CHANCE
    # choose the appropriate path wall textures
    if is_path:
        if mossy:
            normal_x = 192
            cracked_x = 256
        else:
            normal_x = 160
            cracked_x = 224
    # choose the appropriate default wall textures
    else:
        if mossy:
            normal_x = 64
            cracked_x = 128
        else:
            normal_x = 32
            cracked_x = 96
    # load the normal and cracked wall images
    normal_image = game.wall_sheet.get_image(normal_x, 0, TILESIZE, TILESIZE)
    cracked_image = game.wall_sheet.get_image(cracked_x, 0, TILESIZE, TILESIZE)
    return normal_image, cracked_image


class Wall(Sprite):
    def __init__(self, game, x, y):
        # add the wall to the all sprites and all walls groups
        self.groups = game.all_sprites, game.all_walls
        Sprite.__init__(self, self.groups)
        self.game = game
        # choose the normal and cracked textures based on the wall type
        self.image, self.hit_image = get_wall_images(self.game, self.game.map.data, x, y)
        self.hit = False
        self.rect = self.image.get_rect()
        # set the wall's position based on its tile on the map
        self.vx, self.vy = 0,0
        self.x = x*TILESIZE
        self.y = y*TILESIZE
        self.rect.x = self.x
        self.rect.y = self.y
        print("wall initialized...")

class HUDTile(Sprite):
    def __init__(self, game, x, y):
        # add the HUD tile to the all sprites group
        self.groups = game.all_sprites
        Sprite.__init__(self, self.groups)
        self.game = game
        # use the dark wall texture for the HUD
        self.image = self.game.menu_tile
        self.rect = self.image.get_rect()
        # set the tile's position based on its tile on the map
        self.x = x * TILESIZE
        self.y = y * TILESIZE
        self.rect.x = self.x
        self.rect.y = self.y


class Particle(Sprite):
    def __init__(self, game, x, y, color=GOLD):
        # add the particle to the all sprites and all particles groups
        self.groups = game.all_sprites, game.all_particles
        Sprite.__init__(self, self.groups)
        self.game = game
        # create a small colored square for the particle
        self.image = pg.Surface((TILESIZE//8, TILESIZE//8))
        self.image.fill(color)
        self.rect = self.image.get_rect()
        # set a random velocity + starting pos for the particle
        self.vel = vec(randint(-180,180),randint(-180,180))
        self.pos = vec(x,y)
        # position the particle at the coin when it is created
        self.rect.center = self.pos
        self.speed = 0.75
        # save the active gameplay time when the particle is created
        self.spawn_time = self.game.active_time
        print("particle initialized...")

    def update(self):
        # update the particle's pos based on its velocity
        self.pos += self.vel * self.speed * self.game.dt
        # eliminate particles after 250 milliseconds of active gameplay
        if self.game.active_time - self.spawn_time >= 250:
            self.kill()
        # make the particles rect match its new position
        self.rect.center = self.pos

class Coin(Sprite):
    def __init__(self, game, x, y):
        # add the coin to the all sprites and all coins groups
        self.groups = game.all_sprites, game.all_coins
        Sprite.__init__(self, self.groups)
        self.game = game
        # load the coin's animation frames
        self.spritesheet = self.game.animation_sheet
        self.load_images()
        # calculate how long each animation frame lasts
        self.frame_duration = 1000 / COIN_ANIMATION_FPS
        # randomize the starting frame and animation timing
        self.current_frame = randint(0, len(self.idle_frames) - 1)
        self.animation_time = randint(0, int(self.frame_duration) - 1)
        # display the randomly selected starting frame
        self.image = self.idle_frames[self.current_frame]
        self.rect = self.image.get_rect()
        # set the coin's position based on its tile on the map
        self.pos = vec(x*TILESIZE, y*TILESIZE)
        self.rect.x = self.pos.x
        self.rect.y = self.pos.y
        print("coin initialized")

    def load_images(self):
        # load the four frames used for the coin's animation
        self.idle_frames = [
            self.spritesheet.get_image(0, 0, TILESIZE, TILESIZE),
            self.spritesheet.get_image(32, 0, TILESIZE, TILESIZE),
            self.spritesheet.get_image(64, 0, TILESIZE, TILESIZE),
            self.spritesheet.get_image(96, 0, TILESIZE, TILESIZE)
        ]

    def animate(self):
        # keep track of the time spent on the current frame
        self.animation_time += self.game.animation_dt
        # advance the animation when enough time has passed
        while self.animation_time >= self.frame_duration:
            self.animation_time -= self.frame_duration
            self.current_frame = (self.current_frame + 1) % len(self.idle_frames)
        # display the correct frame
        self.image = self.idle_frames[self.current_frame]
        
    def update(self):
        # animate the coin and keep it in the same position
        self.animate()
        self.rect.x = self.pos.x
        self.rect.y = self.pos.y

class Portal(Sprite):
    def __init__(self, game, x, y, is_exit=True):
        # add exit portals to the portal collision group
        if is_exit:
            self.groups = game.all_sprites, game.all_portals
        else:
            # spawn portals are only used for visuals
            self.groups = game.all_sprites
        Sprite.__init__(self, self.groups)
        self.game = game
        # load the portal's animation frames
        self.spritesheet = self.game.animation_sheet
        self.load_images()
        # calculate how long each animation frame lasts
        self.frame_duration = 1000 / PORTAL_ANIMATION_FPS
        # randomize the starting frame and animation timing
        self.current_frame = randint(0, len(self.idle_frames) - 1)
        self.animation_time = randint(0, int(self.frame_duration) - 1)
        # display the randomly selected starting frame
        self.image = self.idle_frames[self.current_frame]
        self.rect = self.image.get_rect()
        # set the portal's position based on its tile on the map
        self.vx, self.vy = 0,0
        self.x = x*TILESIZE
        self.y = y*TILESIZE
        self.rect.x = self.x
        self.rect.y = self.y
        # create a smaller hitbox centered on the portal
        self.hit_rect = PORTAL_HIT_RECT.copy()
        self.hit_rect.center = self.rect.center
        print("portal initialized...")

    def load_images(self):
        # load the four frames used for the portal's animation
        self.idle_frames = [
            self.spritesheet.get_image(128, 0, TILESIZE, TILESIZE),
            self.spritesheet.get_image(160, 0, TILESIZE, TILESIZE),
            self.spritesheet.get_image(192, 0, TILESIZE, TILESIZE),
            self.spritesheet.get_image(224, 0, TILESIZE, TILESIZE)
        ]

    def animate(self):
        # keep track of the time spent on the current frame
        self.animation_time += self.game.animation_dt
        # advance the animation when enough time has passed
        while self.animation_time >= self.frame_duration:
            self.animation_time -= self.frame_duration
            self.current_frame = (self.current_frame + 1) % len(self.idle_frames)
        # display the correct frame
        self.image = self.idle_frames[self.current_frame]

    def update(self):
        # animate the portal
        self.animate()

class Spike(Sprite):
    def __init__(self, game, x, y, tile):
        # add the spike to the appropriate sprite groups
        self.groups = game.all_sprites, game.all_spikes
        Sprite.__init__(self, self.groups)
        self.game = game
        # determine the spike's sprite and orientation
        image_x, self.orientation = SPIKE_TYPES[tile]
        # load the correct spike image
        self.image = self.game.spike_sheet.get_image(image_x, 0, TILESIZE, TILESIZE)
        # position the spike on its tile
        self.rect = self.image.get_rect()
        self.rect.x = x * TILESIZE
        self.rect.y = y * TILESIZE
        # create the spike's damage hitboxes
        self.hit_rects = []
        self.create_hitboxes()

    def create_hitboxes(self):
        # get the size of the spike hitboxes
        depth = SPIKE_HITBOX_DEPTH
        margin = SPIKE_HITBOX_MARGIN
        length = TILESIZE - margin * 2
        # get the position of the spike tile
        x = self.rect.x
        y = self.rect.y
        # create the hitbox for bottom spikes
        if "bottom" in self.orientation:
            self.hit_rects.append(pg.Rect(x + margin, y + TILESIZE - depth, length, depth))
        # create the hitbox for top spikes
        if "top" in self.orientation:
            self.hit_rects.append(pg.Rect(x + margin, y, length, depth))
        # create the hitbox for left spikes
        if "left" in self.orientation:
            self.hit_rects.append(pg.Rect(x, y + margin, depth, length))
        # create the hitbox for right spikes
        if "right" in self.orientation:
            self.hit_rects.append(pg.Rect(x + TILESIZE - depth, y + margin, depth, length))

    def touches_rect(self, rect):
        # check whether a rectangle overlaps any spike hitbox
        for hit_rect in self.hit_rects:
            if rect.colliderect(hit_rect):
                return True
        return False