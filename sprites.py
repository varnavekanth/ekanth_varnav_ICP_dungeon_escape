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
# import the ceiling function to calculate movement substeps
from math import ceil
# create a shortcut for pygame's vector class we can use it in our code here
vec = pg.math.Vector2

# check whether the first sprite's hit rect collides with second sprites hit rect
def collide_hit_rect(one, two):
    return one.hit_rect.colliderect(two.rect)

# check whether the player touches a portal's hitbox
def collide_portal(player, portal):
    return player.hit_rect.colliderect(portal.hit_rect)

def collide_with_walls(sprite, group, dir):
    # check whether the sprite is overlapping any walls
    hits = pg.sprite.spritecollide(sprite, group, False, collide_hit_rect)
    # no collision occurred
    if not hits:
        return
    # resolve horizontal collisions
    if dir == 'x':
        # moving right
        if sprite.vel.x > 0:
            wall = min(hits, key=lambda wall: wall.rect.left)
            sprite.hit_rect.right = wall.rect.left
        # moving left
        elif sprite.vel.x < 0:
            wall = max(hits, key=lambda wall: wall.rect.right)
            sprite.hit_rect.left = wall.rect.right
        else:
            return
        # crack the wall when the player runs into it
        sprite.collide_with_stuff(wall)
        # synchronize the position and stop horizontal movement
        sprite.pos.x = sprite.hit_rect.centerx
        sprite.vel.x = 0
    # resolve vertical collisions
    elif dir == 'y':
        # falling onto a wall
        if sprite.vel.y > 0:
            wall = min(hits, key=lambda wall: wall.rect.top)
            sprite.hit_rect.bottom = wall.rect.top
            # crack the wall when landing after a jump
            if sprite.jumping:
                sprite.collide_with_stuff(wall)
            sprite.jumping = False
        # jumping into a ceiling
        elif sprite.vel.y < 0:
            wall = max(hits, key=lambda wall: wall.rect.bottom)
            sprite.hit_rect.top = wall.rect.bottom
            # crack the wall when hitting it from below
            sprite.collide_with_stuff(wall)
        else:
            return
        # synchronize the position and stop vertical movement
        sprite.pos.y = sprite.hit_rect.centery
        sprite.vel.y = 0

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
        # keep track of the player's portal activation progress
        self.activating_portal = None
        self.portal_activation_start = None
        self.portal_completed_at = None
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
        # count the jumps performed during this attempt
        self.jumps = 0
        # set the jumping status detector to false
        self.jumping = False
        # keep track of whether the jump key is being held
        self.jump_key_held = False
        # keep track of the jump forgiveness windows
        self.coyote_until = None
        self.jump_buffer_until = None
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
        # determine movement direction and update the player's facing
        if left_pressed and not right_pressed:
            self.dir = "left"
            self.facing = "left"
        elif right_pressed and not left_pressed:
            self.dir = "right"
            self.facing = "right"
        # remember new jump inputs for a short period
        if jump_pressed and not self.jump_key_held:
            self.jump_buffer_until = self.game.active_time + JUMP_BUFFER_TIME
        # keep track of whether the jump key is still being held
        self.jump_key_held = jump_pressed

    def update_horizontal_movement(self):
        # choose movement settings based on whether the player is grounded
        if self.grounded:
            acceleration = PLAYER_GROUND_ACC
            braking = PLAYER_GROUND_BRAKE
            reversal = PLAYER_GROUND_REVERSE
        else:
            acceleration = PLAYER_AIR_ACC
            braking = PLAYER_AIR_BRAKE
            reversal = PLAYER_AIR_REVERSE
        # determine the player's maximum horizontal speed
        max_speed = PLAYER_MAX_SPEED
        # reduce acceleration and maximum speed while slowed
        if self.is_slowed():
            acceleration *= SPIKE_ACC_MULTIPLIER
            max_speed *= SPIKE_SPEED_MULTIPLIER
        # accelerate or reverse toward the left
        if self.dir == "left":
            if self.vel.x > 0:
                self.vel.x = max(0, self.vel.x - reversal)
            else:
                self.vel.x -= acceleration
        # accelerate or reverse toward the right
        elif self.dir == "right":
            if self.vel.x < 0:
                self.vel.x = min(0, self.vel.x + reversal)
            else:
                self.vel.x += acceleration
        # gradually stop when neither direction is pressed
        else:
            if self.vel.x > 0:
                self.vel.x = max(0, self.vel.x - braking)
            elif self.vel.x < 0:
                self.vel.x = min(0, self.vel.x + braking)
        # limit horizontal velocity to the current maximum speed
        self.vel.x = max(-max_speed, min(self.vel.x, max_speed))
    
    def update_vertical_movement(self):
        # apply weaker gravity while the player is rising
        if self.vel.y < 0:
            self.acc.y = PLAYER_GRAV
        # apply stronger gravity while the player is falling
        else:
            self.acc.y = PLAYER_FALL_GRAV
        # update the player's vertical velocity
        self.vel.y += self.acc.y
        # prevent the player from falling too quickly
        self.vel.y = min(self.vel.y, PLAYER_MAX_FALL_SPEED)
    
    def collide_with_stuff(self, wall):
        # change the wall's image if it has not already been hit
        if not wall.hit:
            wall.image = wall.hit_image
            wall.hit = True
            self.game.collide_snd.play()

    def jump(self):
        # check whether coyote time is still available
        can_coyote_jump = (self.coyote_until is not None and self.game.active_time <= self.coyote_until)
        # only allow jumping from the ground or during coyote time
        if self.grounded or can_coyote_jump:
            self.game.jump_sound.play()
            # only count jumps before the player has finished the level
            if not self.finished and not self.incomplete:
                self.jumps += 1
            self.jumping = True
            self.grounded = False
            self.vel.y = -PLAYER_JUMP
            # consume both jump forgiveness windows
            self.coyote_until = None
            self.jump_buffer_until = None

    def check_buffered_jump(self):
        # check whether a jump input has been buffered
        if self.jump_buffer_until is None:
            return
        # discard the jump input if the buffer has expired
        if self.game.active_time > self.jump_buffer_until:
            self.jump_buffer_until = None
            return
        # attempt to perform the buffered jump
        self.jump()
    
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
        # clear jump forgiveness windows after teleporting
        self.coyote_until = None
        self.jump_buffer_until = None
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
                # cancel portal activation whenever the player hits a spike
                self.reset_portal_activation()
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
        # track held jump keys without buffering new jump inputs
        keys = pg.key.get_pressed()
        if self.game.player_count == 1:
            self.jump_key_held = keys[pg.K_UP] or keys[pg.K_w]
        elif self.player_number == 1:
            self.jump_key_held = keys[pg.K_UP]
        else:
            self.jump_key_held = keys[pg.K_w]
        # teleport once the impact delay has ended
        if elapsed >= SPIKE_IMPACT_DELAY:
            self.teleport_to_safe_position()
            self.impact_start = None
        # update the player's appearance
        self.animate()
    
    def reset_portal_activation(self):
        # clear the player's current portal activation
        self.activating_portal = None
        self.portal_activation_start = None
    
    def check_portal(self):
        # only check portal collisions for active players
        if self.finished or self.incomplete:
            return
        # check whether the player is touching any exit portals
        hits = pg.sprite.spritecollide(self, self.game.all_portals, False, collide_portal)
        # reset activation if the player leaves the portal
        if not hits:
            self.reset_portal_activation()
            return
        # continue activating the current portal if still touching it
        if self.activating_portal in hits:
            return
        # begin activating a new portal
        self.activating_portal = hits[0]
        self.portal_activation_start = self.game.active_time
    
    def update_portal_activation(self):
        # prevent finished or incomplete players from activating portals
        if self.finished or self.incomplete:
            return
        # check whether the player is currently activating a portal
        if self.activating_portal is None:
            return
        # calculate how long the player has been touching the portal
        elapsed = self.game.active_time - self.portal_activation_start
        # finish the level once the portal is fully activated
        if elapsed >= PORTAL_ACTIVATION_TIME:
            self.finished = True
            # remember when the portal was fully activated
            self.portal_completed_at = self.game.active_time
            # clear any remaining spike damage effects
            self.slowdown_until = 0
            self.damage_flash_start = None
            # remember which exit portal the player activated
            self.game.last_exit_rect = self.activating_portal.rect.copy()
            # calculate and award the player's level score
            self.calculate_level_score()
    
    def get_portal_activation_opacity(self):
        # hide feedback if the player is not activating a portal
        if self.activating_portal is None or self.incomplete:
            return 0
        # keep the feedback fully visible during activation
        if not self.finished:
            return 1
        # keep the final activated portal visible during the transition
        if (
            self.game.completion_start is not None
            and self.portal_completed_at == self.game.completion_start
            and self.activating_portal.rect == self.game.last_exit_rect
        ):
            return 1
        # calculate the time since the player completed activation
        elapsed = self.game.active_time - self.portal_completed_at
        # keep the feedback fully visible during the initial hold
        if elapsed < PORTAL_PROGRESS_HOLD:
            return 1
        # gradually fade out the feedback
        fade_elapsed = elapsed - PORTAL_PROGRESS_HOLD
        opacity = 1 - fade_elapsed / PORTAL_PROGRESS_FADE
        return max(0, min(1, opacity))
    
    def get_portal_activation_progress(self):
        # hide the progress bar once the feedback has faded out
        if self.get_portal_activation_opacity() <= 0:
            return None
        # keep completed progress bars completely filled
        if self.finished:
            return 1.0
        # calculate the player's current activation progress
        elapsed = self.game.active_time - self.portal_activation_start
        progress = elapsed / PORTAL_ACTIVATION_TIME
        # keep progress between zero and one
        return max(0, min(1, progress))
    
    def check_grounded(self):
        # prevent rising players from being considered grounded
        if self.vel.y < 0:
            return False
        # check for a wall directly underneath the player
        ground_rect = self.hit_rect.move(0, 1)
        for wall in self.game.all_walls:
            if ground_rect.colliderect(wall.rect):
                if self.hit_rect.bottom <= wall.rect.top:
                    return True
        return False
    
    def move_with_collisions(self):
        # determine how many movement substeps are required
        distance = max(abs(self.vel.x), abs(self.vel.y))
        steps = max(1, ceil(distance / MAX_COLLISION_STEP))
        # calculate the movement for each substep
        step_x = self.vel.x / steps
        step_y = self.vel.y / steps
        # divide the player's movement into smaller steps
        for i in range(steps):
            # move horizontally if no wall has stopped the player
            if self.vel.x != 0:
                self.pos.x += step_x
                self.hit_rect.centerx = self.pos.x
                # resolve horizontal wall collisions
                collide_with_walls(self, self.game.all_walls, 'x')
            # move vertically if no wall has stopped the player
            if self.vel.y != 0:
                self.pos.y += step_y
                self.hit_rect.centery = self.pos.y
                # resolve vertical wall collisions
                collide_with_walls(self, self.game.all_walls, 'y')
            # synchronize the player's sprite and damage hitbox
            self.rect.center = self.hit_rect.center
            self.damage_rect.center = self.hit_rect.center
            # collect coins before checking for hazards
            self.collect_coins()
            # stop all remaining movement if a spike is hit
            if self.check_spikes():
                return True
            # check whether the player has reached an exit
            self.check_portal()
        # report that no spike collision occurred
        return False
    
    def update(self):
        # animate incomplete players without allowing movement
        if self.incomplete:
            self.animate_statue()
            return
        # handle the impact freeze before normal movement
        if self.impact_start is not None:
            self.update_impact()
            return
        # reset acceleration before updating movement
        self.acc = vec(0, 0)
        # determine whether the player is currently grounded
        self.grounded = self.check_grounded()
        # refresh coyote time while standing on a platform
        if self.grounded:
            self.coyote_until = self.game.active_time + COYOTE_TIME
        # check which keys are being pressed
        self.get_keys()
        # update the player's individual timer
        self.update_timer()
        # attempt to perform any buffered jump
        self.check_buffered_jump()
        # update horizontal movement based on input and grounded status
        self.update_horizontal_movement()
        # update vertical movement based on gravity
        self.update_vertical_movement()
        # move the player and check for collisions in smaller steps
        hit_spike = self.move_with_collisions()
        # update portal activation after all movement and collisions
        if not hit_spike:
            self.update_portal_activation()
        # check whether the player is standing on a wall
        self.grounded = self.check_grounded()
        # reset jumping if the player has landed
        if self.grounded:
            self.jumping = False
        # only update safe positions and buffered jumps if no spike was hit
        if not hit_spike:
            self.save_safe_position()
            # refresh coyote time and perform buffered jumps upon landing
            if self.grounded:
                self.coyote_until = self.game.active_time + COYOTE_TIME
                self.check_buffered_jump()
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

    def apply_activation_brightness(self, progress):
        # retrieve the current portal animation frame
        frame = self.idle_frames[self.current_frame]
        # display the normal frame if no activation is occurring
        if progress <= 0:
            self.image = frame
            return
        # calculate the brightness based on activation progress
        brightness = int(PORTAL_MAX_BRIGHTNESS * progress)
        # create a copy that preserves the sprite's transparency
        self.image = frame.convert_alpha()
        # brighten the visible portal without modifying the original frame
        self.image.fill((brightness, brightness, brightness), special_flags=pg.BLEND_RGB_ADD)
    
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