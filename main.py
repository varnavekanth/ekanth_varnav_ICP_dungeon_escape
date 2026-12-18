# this file was created by Varnav Ekanth
# code inspired by game dev Chris Bradfield who was inspired by Notch

'''
chunks of logic/code were created with the help of my parents, namely:
    popup menus/overlays, spikes/logic related to spikes, player movement overhaul (pushed to github on Dec 15)
    changes in hitbox logic and collison detection (same Dec 15th push), coyote time and jump buffering

i used ChatGPT to help with brainstorming, coming up with equations, and debugging in these places:
    time based scoring equation. prompt used was "I am creating a platformer game that uses a timer to track the
        player from the start of the level to the end and want to use collectible coins as a multiplier to the
        score. what different equations would be usable to calculate the overall score for a level?"
    iris out transition. prompt used was "I am creating a platformer game and want to have an iris out effect
        when the player reaches the level's destination and i need to transition to the level complete screen.
        what would be the best way to go about this? I'm stuck and I need something to get me thinking.
    level generation. prompt used was "I am creating a platform game. the player can jump 3.5 blocks upward and
        with one jump, can clear 3 tiles. my game has coins, spikes, and an end portal. help me brainstorm
        different layouts i could have for my levels"
    debugging. prompts used were along the lines of "I implemented [xx] feature into my code, but [xx] is going
        wrong. I've tried doing [xx] but it's still not working. is there something i might be missing or another
        strategy i can try to debug this?"

pretty much every other instance i resorted to the python documentation and used a few youtube videos but i
    don't have the links to those youtube videos :(
'''

# import the pygame module as pg so that we can use it within our code
import pygame as pg
# import path from os so we can use it in our code here
from os import path
# import everything from sprites so we can use that in our code here
from sprites import *
# import everything from settings so we can use that in our code here
from settings import *
# import everything from utils so we can use that in our code here
from utils import *
# import randint to randomize the menu animations
from random import randint

'''
Data types: boolean, JSON, strings, integers, floats, etc

Input (events): keyboard, mouse, right click, voice, power button, eye tracking, camera, gyroscoping,
electrostatic, location, volume, microphone

Process: cursor position, position of the player, score, enemy position, velocity, aim in FPS

Output: graphics (things are drawn), sound (jump, power up, walking), haptics

GOALS: reach the end of the level as quickly as possible; collect coins along the way; avoid spikes;
        maximize score across all levels

RULES: collecting coins increases the score multiplier; the base score depends on level completion time;
        hitting spikes removes hearts and temporarily slows movement; losing all hearts results in an incomplete;
        exit portals require sustained contact to activate

FEEDBACK: sound effects for jumping, collecting coins, and collisions; particle effects for coin collection and
        spike collisions; damage flashes and slowdown tints; portal activation progress bars; animated level
        transitions and score calculations

FREEDOM: players can move, jump, explore alternate paths, collection optional coins, choose between available
        exits, and replay levels
'''

# create the class Game
class Game:
    def __init__(self):
        # initializes the class with running and playing attributes
        pg.init()
        pg.mixer.init()
        self.screen = pg.display.set_mode((WIDTH, HEIGHT))
        print("game initialized...")
        pg.display.set_caption(TITLE)
        self.running = True
        self.playing = True
        self.clock = pg.time.Clock()
        # keep track of animation time during active gameplay
        self.animation_dt = 0
        self.active_time = 0
        # keep track of the level completion transition
        self.completion_start = None
        self.last_exit_rect = None
        # keep track of the score calculation animation
        self.results_elapsed = 0
        # keep track of double enter presses
        self.last_enter_press = None
        self.enter_held = False
        # keep track of the high score for each game mode
        self.high_score_single = 0
        self.high_score_multi = 0
        self.score = 0
        # keep track of how many players are playing
        self.player_count = 1
        # keep track of player 2's score
        self.score2 = 0
        self.level_start_score2 = 0
        # remember which screen opened the player selection popup
        self.mode_origin = "start"
        # create a list of all playable levels in the game
        self.levels = [path.join(LEVEL_FOLDER, f"level{i}.txt") for i in range(1, LEVEL_COUNT + 1)]
        # keep track of which level the player is on
        self.current_level = 0
        # keep track of whether the player has completed the game
        self.game_completed = False
        # keep track of whether the current run qualifies for a high score
        self.high_score_eligible = False
        # keep track of whether the current run set a new high score
        self.new_high_score = False
        # keep track of which screen is currently being displayed
        self.game_state = "start"
        # remember which screen opened the menu confirmation popup
        self.previous_state = "start"
        # creates rectangles for the menu buttons
        self.play_button = pg.Rect(WIDTH/2 - 150, 440, 300, 80)
        self.levels_button = pg.Rect(WIDTH/2 - 150, 550, 300, 80)
        self.how_to_play_button = pg.Rect(WIDTH/2 - 150, 660, 300, 80)
        self.back_button = pg.Rect(WIDTH/2 - 150, 660, 300, 80)
        self.continue_button = pg.Rect(WIDTH/2 - 150, 760, 300, 64)
        self.replay_button = pg.Rect(WIDTH/2 - 150, 840, 300, 64)
        # create the menu button for the level completion screen
        self.complete_menu_button = pg.Rect(WIDTH/2 - 150, 920, 300, 64)
        # keep track of which level the player selected
        self.selected_level = 0
        # create the buttons for the level selector
        self.level_buttons = []
        for row in range(5):
            for col in range(4):
                self.level_buttons.append(pg.Rect(90 + col*160, 240 + row*100, 140, 80))
        # create the back button for the level selector
        self.levels_back_button = pg.Rect(WIDTH/2 - 150, 820, 300, 80)
        # create the rectangle for confirmation popups
        self.confirm_panel = pg.Rect(80, 332, 640, 360)
        # create the how to play popup and close button
        self.how_to_play_panel = pg.Rect(50, 112, 700, 800)
        self.how_to_play_close_button = pg.Rect(WIDTH/2 - 100, 805, 200, 70)
        # create the buttons used in the confirmation popups
        self.yes_button = pg.Rect(180, 580, 200, 70)
        self.no_button = pg.Rect(420, 580, 200, 70)
        self.ok_button = pg.Rect(300, 580, 200, 70)
        # create the buttons for selecting the number of players
        self.one_player_button = pg.Rect(136, 492, 248, 80)
        self.two_player_button = pg.Rect(416, 492, 248, 80)
        # create the pause button on the HUD
        self.pause_button = pg.Rect(16, 24, 48, 48)
        # create the pause menu's background
        self.pause_panel = pg.Rect(100, 220, 600, 640)
        # create the buttons used in the pause menu
        self.resume_button = pg.Rect(200, 340, 400, 80)
        self.restart_level_button = pg.Rect(200, 440, 400, 80)
        self.restart_game_button = pg.Rect(200, 540, 400, 80)
        self.menu_button = pg.Rect(200, 640, 400, 80)
        self.cancel_button = pg.Rect(200, 740, 400, 80)
        # create the sound button on the HUD
        self.sound_button = pg.Rect(WIDTH - 64, 24, 48, 48)
        # keep track of whether sound is enabled
        self.sound_on = True
        # create paths to the game and images folders
        self.game_dir = path.dirname(__file__)
        self.img_dir = path.join(self.game_dir, 'images')
        # load the sprite sheets used in the game
        self.player_sheet = Spritesheet(path.join(self.img_dir, "player_sprite_sheet.png"))
        self.animation_sheet = Spritesheet(path.join(self.img_dir, "animation_sprite_sheet.png"))
        self.button_sheet = Spritesheet(path.join(self.img_dir, "HUD_buttons_sprite_sheet.png"))
        self.wall_sheet = Spritesheet(path.join(self.img_dir, "walls_sprite_sheet.png"))
        self.spike_sheet = Spritesheet(path.join(self.img_dir, "spikes_sprite_sheet.png"))
        self.heart_sheet = Spritesheet(path.join(self.img_dir, "hearts_sprite_sheet.png"))
        # load and scale the heart images
        self.load_heart_images()
        # use the HUD texture as the temporary menu background
        self.menu_tile = self.wall_sheet.get_image(0, 0, TILESIZE, TILESIZE)
        # load the images used for the pause and sound buttons
        self.pause_image = self.button_sheet.get_image(0, 0, TILESIZE, TILESIZE)
        self.resume_image = self.button_sheet.get_image(32, 0, TILESIZE, TILESIZE)
        self.sound_on_image = self.button_sheet.get_image(64, 0, TILESIZE, TILESIZE)
        self.sound_off_image = self.button_sheet.get_image(96, 0, TILESIZE, TILESIZE)
        # scale the images to match the size of the HUD buttons
        self.pause_image = pg.transform.scale(self.pause_image, (48, 48))
        self.resume_image = pg.transform.scale(self.resume_image, (48, 48))
        self.sound_on_image = pg.transform.scale(self.sound_on_image, (48, 48))
        self.sound_off_image = pg.transform.scale(self.sound_off_image, (48, 48))
        # keep track of the menu's independent animation time
        self.menu_animation_time = 0
        # generate the menu background when the game launches
        self.load_menu_background()
        # create paths to both high score files
        self.single_save_file = path.join(self.game_dir, "highscore_single.txt")
        self.multi_save_file = path.join(self.game_dir, "highscore_multi.txt")
        # load the saved high score for each game mode
        self.high_score_single = self.load_high_score(self.single_save_file)
        self.high_score_multi = self.load_high_score(self.multi_save_file)
        # keep track of the score at the beginning of each level
        self.level_start_score = 0
        # initialize the run statistics
        self.reset_run_statistics()

    def load_heart_images(self):
        # load the three heart images
        red_heart = self.heart_sheet.get_image(0, 0, TILESIZE, TILESIZE)
        green_heart = self.heart_sheet.get_image(32, 0, TILESIZE, TILESIZE)
        empty_heart = self.heart_sheet.get_image(64, 0, TILESIZE, TILESIZE)
        # store the heart images without their transparent padding
        self.heart_images = []
        for image in [red_heart, green_heart, empty_heart]:
            cropped = image.subsurface(image.get_bounding_rect()).copy()
            self.heart_images.append(cropped)
        # scale the hearts for the single player HUD
        self.single_heart_images = [pg.transform.scale(image, HEART_HUD_SIZE_SINGLE) for image in self.heart_images]
        # scale the hearts for the multiplayer HUD
        self.multi_heart_images = [pg.transform.scale(image, HEART_HUD_SIZE_MULTI) for image in self.heart_images]
        # scale the hearts for the results screen
        self.results_heart_images = [pg.transform.scale(image, HEART_RESULTS_SIZE) for image in self.heart_images]
    
    def load_high_score(self, filename):
        # read the saved high score from the file
        try:
            with open(filename, 'r') as file:
                return int(file.read())
        # create a new high score file if needed
        except (FileNotFoundError, ValueError):
            with open(filename, 'w') as file:
                file.write("0")
            return 0
    
    def load_data(self, map):
        # get the folder that the game is located in
        self.game_dir = path.dirname(__file__)
        # create paths to the image and audio folders
        self.img_dir = path.join(self.game_dir, 'images')
        self.snd_dir = path.join(self.game_dir, 'audio')
        # load the sounds for collecting coins and jumping
        self.pickup_snd = pg.mixer.Sound(path.join(self.snd_dir, "coin.wav"))
        self.jump_sound = pg.mixer.Sound(path.join(self.snd_dir, "jump.wav"))
        self.collide_snd = pg.mixer.Sound(path.join(self.snd_dir, "impact.wav"))
        # apply the player's current sound settings
        self.apply_sound_settings()
        # load the map from the map file
        self.map = Map(path.join(self.game_dir, map))

    def apply_sound_settings(self):
        # use the original sound volumes if sound is enabled
        if self.sound_on:
            self.pickup_snd.set_volume(1.0)
            self.jump_sound.set_volume(0.7)
            self.collide_snd.set_volume(0.2)
            pg.mixer.music.set_volume(1.0)
        # mute all sounds if sound is disabled
        else:
            pg.mixer.stop()
            self.pickup_snd.set_volume(0)
            self.jump_sound.set_volume(0)
            self.collide_snd.set_volume(0)
            pg.mixer.music.set_volume(0)

    def toggle_sound(self):
        # switch the sound setting to its opposite value
        self.sound_on = not self.sound_on
        # apply the new sound setting
        self.apply_sound_settings()

    def level_exists(self, level):
        # check if the level is in the list of levels
        if 0 <= level < len(self.levels):
            # check if the level's map file actually exists
            return path.isfile(path.join(self.game_dir, self.levels[level]))
        return False

    def open_player_selection(self, level):
        # remember which level the player wants to start at
        self.selected_level = level
        # remember which screen opened the popup
        self.mode_origin = self.game_state
        # display the player selection popup
        self.game_state = "select_players"

    def reset_run_statistics(self):
        # reset shared statistics for the new run
        self.levels_played = 0
        self.hazard_levels_played = 0
        self.level_resets = 0
        self.total_playtime = 0
        # keep separate statistics for each player
        self.run_stats = {
            number: {
                "time": 0,
                "coins": 0,
                "incomplete": 0,
                "hearts_lost": 0,
                "flawless": 0,
                "jumps": 0
            }
            for number in (1, 2)
        }

    def record_level_statistics(self):
        # only record the attempt the players choose to continue from
        self.levels_played += 1
        has_spikes = len(self.all_spikes) > 0
        if has_spikes:
            self.hazard_levels_played += 1
        # retrieve the players currently in the game
        players = [self.player]
        if self.player_count == 2:
            players.append(self.player2)
        # record each player's statistics
        for player in players:
            stats = self.run_stats[player.player_number]
            stats["time"] += player.elapsed_time
            stats["coins"] += player.coins
            stats["hearts_lost"] += PLAYER_MAX_HEALTH - player.health
            stats["jumps"] += player.jumps
            # count incomplete or flawless results
            if player.incomplete:
                stats["incomplete"] += 1
            elif has_spikes and player.finished and player.health == PLAYER_MAX_HEALTH:
                stats["flawless"] += 1
    
    def start_game(self, level=0, player_count=1):
        # reset all statistics for the new run
        self.reset_run_statistics()
        # reset both players' scores
        self.score = 0
        self.score2 = 0
        # set the number of players and starting level
        self.player_count = player_count
        self.current_level = level
        self.game_completed = False
        # only runs starting from level 1 qualify for high scores
        self.high_score_eligible = (level == 0)
        # reset the new high score indicator
        self.new_high_score = False
        # load the selected level and begin gameplay
        self.new()
        self.game_state = "playing"

    def restart_level(self):
        # count the discarded level attempt
        self.level_resets += 1
        # remove the points both players earned during the current level
        self.score = self.level_start_score
        self.score2 = self.level_start_score2
        # stop any sound effects currently playing
        pg.mixer.stop()
        # reload the current level
        self.new()
        self.game_state = "playing"

    def restart_game(self):
        # stop any sound effects currently playing
        pg.mixer.stop()
        # reset the entire game and start at level 1
        self.start_game(0, self.player_count)

    def open_menu_confirmation(self):
        # remember the screen the player was previously on
        self.previous_state = self.game_state
        # display the return to menu confirmation popup
        self.game_state = "confirm_menu"

    def return_to_menu(self):
        # stop any sound effects currently playing
        pg.mixer.stop()
        # reset both players' progress
        self.score = 0
        self.score2 = 0
        self.level_start_score = 0
        self.level_start_score2 = 0
        self.reset_run_statistics()
        # reset the game's status
        self.current_level = 0
        self.player_count = 1
        self.game_completed = False
        # clear the high score status of the previous run
        self.high_score_eligible = False
        self.new_high_score = False
        # return to the game's start screen
        self.game_state = "start"
    
    def new(self):
        # reset the level completion animations
        self.completion_start = None
        self.last_exit_rect = None
        self.results_elapsed = 0
        self.last_enter_press = None
        # reset the tutorial message for the current level
        self.tutorial_message = TUTORIAL_MESSAGES.get(self.current_level + 1)
        self.tutorial_start = None
        # load the map for the player's current level
        self.load_data(self.levels[self.current_level])
        # save both player scores before starting the level
        self.level_start_score = self.score
        self.level_start_score2 = self.score2
        # create the different sprite groups used in the game
        self.all_sprites = pg.sprite.Group()
        self.all_walls = pg.sprite.Group()
        self.all_coins = pg.sprite.Group()
        self.all_particles = pg.sprite.Group()
        self.all_portals = pg.sprite.Group()
        self.all_spikes = pg.sprite.Group()
        # go through each tile in the map and create the correct sprite
        for row, tiles in enumerate(self.map.data):
            for col, tile, in enumerate(tiles):
                if tile == 'H':
                    HUDTile(self, col, row)
                if tile == '1':
                    Wall(self, col, row)
                if tile == 'C':
                    Coin(self, col, row)
                if tile == 'E':
                    Portal(self, col, row, True)
                if tile in SPIKE_TYPES:
                    Spike(self, col, row, tile)
        # reset player 2 before loading the level
        self.player2 = None
        # go through the map again and create the players
        for row, tiles in enumerate(self.map.data):
            for col, tile, in enumerate(tiles):
                if tile == 'P':
                    # create a decorative portal at the player's spawn point
                    Portal(self, col, row, False)
                    # create player 1
                    self.player = Player(self, col, row, 1)
                    # create player 2 if two player mode is selected
                    if self.player_count == 2:
                        self.player2 = Player(self, col, row, 2)
        # prevent loading time from affecting the animations
        self.animation_dt = 0
        self.clock.tick()

    def next_level(self):
        # record the accepted level results
        self.record_level_statistics()
        # check if there is another level to load
        if self.current_level < len(self.levels) - 1:
            self.current_level += 1
            # load the next level and resume gameplay
            self.new()
            self.game_state = "playing"
        else:
            # mark the game as completed
            self.game_completed = True
            self.game_state = "game_over"
            # check whether the completed run set a new high score
            self.save_high_score()
    
    def run(self):
        # uses events that happen to influence how it's drawn
        self.playing = True
        while self.playing:
            # calculate the amount of time that passed since the last frame
            self.dt = self.clock.tick(FPS) / 1000
            # only advance gameplay animation time while playing
            if self.game_state == "playing":
                self.animation_dt = self.dt * 1000
            else:
                self.animation_dt = 0
            # check for keyboard and mouse events
            self.events()
            # prevent time from advancing when gameplay is paused
            if self.game_state != "playing":
                self.animation_dt = 0
            # stop updating the game if the player closed the window
            if not self.playing:
                break
            # check whether a non-gameplay menu is being displayed
            if self.game_state in (
                "start", "levels", "select_players", "confirm_level",
                "missing_level", "how_to_play", "level_complete", "game_over"
            ):
                self.menu_animation_time += self.dt * 1000
            # animate the menu background during the completion crossfade
            elif self.game_state == "playing" and self.completion_start is not None:
                elapsed = self.active_time - self.completion_start
                if elapsed >= COMPLETION_DELAY + IRIS_DURATION + IRIS_HOLD:
                    self.menu_animation_time += self.animation_dt
            # continue menu animations behind a completion screen popup
            elif self.game_state == "confirm_menu":
                if self.previous_state == "level_complete" or self.previous_state == "game_over":
                    self.menu_animation_time += self.dt * 1000
            # update the game and draw the new frame
            self.update()
            self.draw()

    def close_popup(self):
        # return to the screen that opened the player selection popup
        if self.game_state == "select_players": self.game_state = self.mode_origin
        # return to the level selector
        elif self.game_state == "confirm_level" or self.game_state == "missing_level": self.game_state = "levels"
        # return to the start screen
        elif self.game_state == "how_to_play":
            self.game_state = "start"
        # resume gameplay
        elif self.game_state == "paused": self.game_state = "playing"
        # return to the screen that opened the menu confirmation
        elif self.game_state == "confirm_menu": self.game_state = self.previous_state
    
    def handle_enter_press(self):
        # check whether the completion transition is playing
        transition_playing = (self.game_state == "playing" and self.completion_start is not None)
        # check whether the score calculation is still being revealed
        results_playing = (self.game_state == "level_complete" and self.get_results_stage() < self.get_final_results_stage())
        # ignore enter outside the completion animations
        if not transition_playing and not results_playing:
            self.last_enter_press = None
            return
        # get the current time of the enter press
        now = pg.time.get_ticks()
        # check whether enter was pressed twice within the skip interval
        if self.last_enter_press is not None:
            if now - self.last_enter_press <= SKIP_INTERVAL:
                # skip the remaining transition and results animation
                self.open_completion_screen(True)
                return
        # remember the first enter press
        self.last_enter_press = now
    
    def events(self):
        # look through all events that occur in the game
        for event in pg.event.get():
            # close the game
            if event.type == pg.QUIT:
                self.playing = False
                self.running = False
                return
            # check whether the enter key has been released
            if event.type == pg.KEYUP:
                if event.key == pg.K_RETURN:
                    self.enter_held = False
            # check for keyboard shortcuts
            if event.type == pg.KEYDOWN:
                # check for the completion animation skip shortcut
                if event.key == pg.K_RETURN:
                    # prevent holding enter from counting as multiple presses
                    if not self.enter_held:
                        self.enter_held = True
                        self.handle_enter_press()
                    continue
                # use escape to pause the game or close a popup
                if event.key == pg.K_ESCAPE:
                    # reset the completion animation skip detector
                    self.last_enter_press = None
                    if self.game_state == "playing":
                        self.game_state = "paused"
                    elif self.game_state == "levels":
                        self.game_state = "start"
                    else:
                        self.close_popup()
                    continue
                # only allow restarting during gameplay or while paused
                if self.game_state == "playing" or self.game_state == "paused":
                    # restart the current level when R or backslash is pressed
                    if event.key == pg.K_r or event.key == pg.K_BACKSLASH:
                        self.restart_level()
                    # restart the entire game when G or slash is pressed
                    elif event.key == pg.K_g or event.key == pg.K_SLASH:
                        self.restart_game()
            # check if the left mouse button was clicked
            if event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
                # check which buttons were clicked on the start screen
                if self.game_state == "start":
                    if self.play_button.collidepoint(event.pos):
                        self.open_player_selection(0)
                    elif self.levels_button.collidepoint(event.pos):
                        self.game_state = "levels"
                    elif self.how_to_play_button.collidepoint(event.pos):
                        self.game_state = "how_to_play"
                # close the how to play popup
                elif self.game_state == "how_to_play":
                    if self.how_to_play_close_button.collidepoint(event.pos):
                        self.close_popup()
                # check how many players the user selected
                elif self.game_state == "select_players":
                    if self.one_player_button.collidepoint(event.pos):
                        self.start_game(self.selected_level, 1)
                    elif self.two_player_button.collidepoint(event.pos):
                        self.start_game(self.selected_level, 2)
                # return from the levels screen
                elif self.game_state == "levels":
                    if self.levels_back_button.collidepoint(event.pos):
                        self.game_state = "start"
                    else:
                        for i, button in enumerate(self.level_buttons):
                            if button.collidepoint(event.pos):
                                # remember which level was selected
                                self.selected_level = i
                                # display the appropriate popup
                                if self.level_exists(i):
                                    self.game_state = "confirm_level"
                                else:
                                    self.game_state = "missing_level"
                                break
                # check the buttons on the level confirmation popup
                elif self.game_state == "confirm_level":
                    if self.yes_button.collidepoint(event.pos):
                        self.open_player_selection(self.selected_level)
                    elif self.no_button.collidepoint(event.pos):
                        self.game_state = "levels"
                # allow the player to close the unavailable level popup
                elif self.game_state == "missing_level":
                    if self.ok_button.collidepoint(event.pos):
                        self.game_state = "levels"
                # check the HUD buttons during gameplay
                elif self.game_state == "playing":
                    if self.pause_button.collidepoint(event.pos):
                        self.last_enter_press = None
                        self.game_state = "paused"
                    elif self.sound_button.collidepoint(event.pos):
                        self.toggle_sound()
                # check which pause menu button was clicked
                elif self.game_state == "paused":
                    # resume gameplay if the resume or cancel button was clicked
                    if self.resume_button.collidepoint(event.pos) or self.cancel_button.collidepoint(event.pos):
                        self.game_state = "playing"
                    elif self.restart_level_button.collidepoint(event.pos):
                        self.restart_level()
                    elif self.restart_game_button.collidepoint(event.pos):
                        self.restart_game()
                    elif self.menu_button.collidepoint(event.pos):
                        self.open_menu_confirmation()
                # check the return-to-menu confirmation buttons
                elif self.game_state == "confirm_menu":
                    if self.yes_button.collidepoint(event.pos):
                        self.return_to_menu()
                    elif self.no_button.collidepoint(event.pos):
                        self.game_state = self.previous_state
                # check the buttons on the level completion screen
                elif self.game_state == "level_complete":
                    # only allow the buttons to be clicked once they are visible
                    if self.get_results_stage() >= self.get_final_results_stage():
                        if self.continue_button.collidepoint(event.pos):
                            self.next_level()
                        elif self.replay_button.collidepoint(event.pos):
                            self.restart_level()
                        elif self.complete_menu_button.collidepoint(event.pos):
                            self.open_menu_confirmation()
                # return to the start screen after completing the game
                elif self.game_state == "game_over":
                    if self.back_button.collidepoint(event.pos):
                        self.open_menu_confirmation()

    def draw_text(self, text, size, color, x, y, opacity=255):
        # find the game's font and create it at the given size
        font_name = path.join(self.game_dir, "fonts", FONT_NAME)
        font = pg.font.Font(font_name, size)
        # turn the text into a surface that pygame can draw
        text_surface = font.render(text, True, color)
        # apply transparency to the text
        text_surface.set_alpha(opacity)
        text_rect = text_surface.get_rect()
        # position the text and draw it onto the screen
        text_rect.midtop = (x, y)
        self.screen.blit(text_surface, text_rect)

    def load_menu_background(self):
        # create a surface for the stationary parts of the menu background
        self.menu_background = pg.Surface((WIDTH, HEIGHT)).convert()
        self.menu_background.fill(BGCOLOR)
        # create a list to store the animated parts of the background
        self.menu_animations = []
        self.menu_walls = []
        # create a transparent surface to darken the custom background
        self.menu_shade = pg.Surface((WIDTH, HEIGHT), pg.SRCALPHA)
        self.menu_shade.fill((0, 0, 0, 0))
        # create a path to the menu background map
        menu_file = path.join(self.game_dir, "menu_background.txt")
        # use the dark HUD texture if the custom background does not exist
        if not path.isfile(menu_file):
            for y in range(0, HEIGHT, TILESIZE):
                for x in range(0, WIDTH, TILESIZE):
                    self.menu_walls.append((self.menu_tile, (x, y)))
            return
        # load the custom background map
        menu_map = Map(menu_file)
        # load the four coin animation frames
        coin_frames = [
            self.animation_sheet.get_image(i * TILESIZE, 0, TILESIZE, TILESIZE)
            for i in range(4)
        ]
        # load the four portal animation frames
        portal_frames = [
            self.animation_sheet.get_image(i * TILESIZE, 0, TILESIZE, TILESIZE)
            for i in range(4, 8)
        ]
        # go through every tile in the menu background map
        for row, tiles in enumerate(menu_map.data):
            for col, tile in enumerate(tiles):
                # calculate the tile's position on the screen
                position = (col * TILESIZE, row * TILESIZE)
                # draw a default, mossy, or path wall
                if tile == '1':
                    image, hit_image = get_wall_images(self, menu_map.data, col, row)
                    self.menu_walls.append((image, position))
                # add a dark wall to the menu background
                elif tile == 'H':
                    self.menu_walls.append((self.menu_tile, position))
                # add a decorative spike to the menu background
                elif tile in SPIKE_TYPES:
                    image_x, orientation = SPIKE_TYPES[tile]
                    image = self.spike_sheet.get_image(image_x, 0, TILESIZE, TILESIZE)
                    self.menu_walls.append((image, position))
                # add an independently animated coin
                elif tile == 'C':
                    duration = 1000 / COIN_ANIMATION_FPS
                    offset = randint(0, int(duration * 4) - 1)
                    self.menu_animations.append((coin_frames, position, duration, offset))
                # add an independently animated portal
                elif tile == 'E' or tile == 'P':
                    duration = 1000 / PORTAL_ANIMATION_FPS
                    offset = randint(0, int(duration * 4) - 1)
                    self.menu_animations.append((portal_frames, position, duration, offset))
        # darken the custom background so the menu is easier to read
        self.menu_shade.fill((0, 0, 0, int(255 * MENU_DARKNESS / 100)))
    
    def draw_menu_background(self):
        # draw the stationary parts of the menu background
        self.screen.blit(self.menu_background, (0, 0))
        # draw the individual wall textures
        for image, position in self.menu_walls:
            self.screen.blit(image, position)
        # draw the animated parts of the menu background
        for frames, position, duration, offset in self.menu_animations:
            # calculate the current frame of the animation
            frame = int((self.menu_animation_time + offset) / duration)
            frame = frame % len(frames)
            # display the correct animation frame
            self.screen.blit(frames[frame], position)
        # darken the background before drawing the menu
        self.screen.blit(self.menu_shade, (0, 0))

    def draw_button(self, button, text, text_size=36, text_color=WHITE, hover=True):
        # check where the mouse is located
        mouse_pos = pg.mouse.get_pos()
        # change the button's color when the mouse is hovering over it
        if hover and button.collidepoint(mouse_pos):
            color = GRAY
        else:
            color = BGCOLOR
        # draw the button and its outline
        pg.draw.rect(self.screen, color, button)
        pg.draw.rect(self.screen, WHITE, button, 2)
        # create the button's text
        font_name = path.join(self.game_dir, "fonts", FONT_NAME)
        font = pg.font.Font(font_name, text_size)
        text_surface = font.render(text, True, text_color)
        text_rect = text_surface.get_rect()
        # center the text inside the button
        text_rect.center = button.center
        self.screen.blit(text_surface, text_rect)

    def draw_pause_button(self):
        # check if the game is currently paused
        if self.game_state == "paused" or self.game_state == "confirm_menu":
            color = MAROON
            image = self.resume_image
        else:
            image = self.pause_image
            # only allow hover effects during gameplay
            if self.game_state == "playing" and self.pause_button.collidepoint(pg.mouse.get_pos()):
                color = GRAY
            else:
                color = BGCOLOR
        # draw the button's background
        pg.draw.rect(self.screen, color, self.pause_button)
        # draw the correct pause or resume image
        self.screen.blit(image, self.pause_button.topleft)
        # draw the button's outline
        pg.draw.rect(self.screen, WHITE, self.pause_button, 2)

    def draw_sound_button(self):
        # choose the image and background based on the sound setting
        if not self.sound_on:
            image = self.sound_off_image
            color = MAROON
        else:
            image = self.sound_on_image
            # only allow hover effects during gameplay
            if self.game_state == "playing" and self.sound_button.collidepoint(pg.mouse.get_pos()):
                color = GRAY
            else:
                color = BGCOLOR
        # draw the button's background
        pg.draw.rect(self.screen, color, self.sound_button)
        # draw the correct sound icon
        self.screen.blit(image, self.sound_button.topleft)
        # draw the button's outline
        pg.draw.rect(self.screen, WHITE, self.sound_button, 2)

    def draw_popup(self, panel):
        # create a transparent surface to darken the screen
        shade = pg.Surface((WIDTH, HEIGHT), pg.SRCALPHA)
        shade.fill((0, 0, 0, 175))
        self.screen.blit(shade, (0,0))
        # draw the popup and its outline
        pg.draw.rect(self.screen, (35, 35, 35), panel)
        pg.draw.rect(self.screen, WHITE, panel, 3)

    def draw_start_screen(self):
        # draw the background
        self.draw_menu_background()
        # display the game's title
        self.draw_text(TITLE.upper(), 72, WHITE, WIDTH/2, 180)
        # only allow hover effects when no popup is open
        hover = self.game_state == "start"
        # draw the menu buttons
        self.draw_button(self.play_button, "PLAY", hover=hover)
        self.draw_button(self.levels_button, "LEVELS", hover=hover)
        self.draw_button(self.how_to_play_button, "HOW TO PLAY", hover=hover)
        # display the saved high score for each game mode
        self.draw_text(f"1 PLAYER HIGH SCORE: {self.high_score_single:06d}", 28, WHITE, WIDTH/2, 825)
        self.draw_text(f"2 PLAYER HIGH SCORE: {self.high_score_multi:06d}", 28, WHITE, WIDTH/2, 870)

    def draw_how_to_play(self):
        # display the start screen behind the popup
        self.draw_start_screen()
        self.draw_popup(self.how_to_play_panel)
        self.draw_text("HOW TO PLAY", 56, WHITE, WIDTH/2, 144)
        # display the single player controls
        self.draw_text("1 PLAYER", 36, WHITE, WIDTH/2, 210)
        self.draw_text("[A/D] or [LEFT/RIGHT] to move", 28, WHITE, WIDTH/2, 255)
        self.draw_text("[W] or [UP] to jump", 28, WHITE, WIDTH/2, 287)
        self.draw_text(r"[R] or [\] to restart level", 28, WHITE, WIDTH/2, 319)
        self.draw_text("[G] or [/] to return to level 1", 28, WHITE, WIDTH/2, 351)
        # separate the game modes
        pg.draw.line(self.screen, SILVER, (85, 393), (715, 393), 1)
        # display the multiplayer controls side by side
        self.draw_text("2 PLAYER", 36, WHITE, WIDTH/2, 410)
        self.draw_text("PLAYER 1 - RED", 32, PLAYER1_COLOR, 225, 459)
        self.draw_text("PLAYER 2 - GREEN", 32, PLAYER2_COLOR, 575, 459)
        # display player 1's controls
        self.draw_text("[LEFT/RIGHT] to move", 28, WHITE, 225, 505)
        self.draw_text("[UP] to jump", 28, WHITE, 225, 539)
        self.draw_text(r"[\] to restart level", 28, WHITE, 225, 573)
        self.draw_text("[/] to return to level 1", 28, WHITE, 225, 607)
        # display player 2's controls
        self.draw_text("[A/D] to move", 28, WHITE, 575, 505)
        self.draw_text("[W] to jump", 28, WHITE, 575, 539)
        self.draw_text("[R] to restart level", 28, WHITE, 575, 573)
        self.draw_text("[G] to return to level 1", 28, WHITE, 575, 607)
        # display the shortcuts shared by both game modes
        pg.draw.line(self.screen, SILVER, (85, 655), (715, 655), 1)
        self.draw_text("BOTH MODES: PRESS [ENTER] TWICE QUICKLY", 28, WHITE, WIDTH/2, 680)
        self.draw_text("to skip level completion animations", 28, WHITE, WIDTH/2, 715)
        self.draw_text("[ESC] to pause or resume gameplay", 28, WHITE, WIDTH/2, 752)
        # draw the button used to close the popup
        self.draw_button(self.how_to_play_close_button, "OK")
    
    def draw_player_selection(self):
        # draw the appropriate screen behind the popup
        if self.mode_origin == "start":
            self.draw_start_screen()
        else:
            self.draw_levels_screen()
        # draw the popup
        self.draw_popup(self.confirm_panel)
        # display the player selection message
        self.draw_text("SELECT MODE", 48, WHITE, WIDTH/2, 385)
        # draw the player selection buttons
        self.draw_button(self.one_player_button, "1 PLAYER")
        self.draw_button(self.two_player_button, "2 PLAYER")

    def draw_levels_screen(self):
        # draw the background and title
        self.draw_menu_background()
        self.draw_text("LEVELS", 64, WHITE, WIDTH/2, 100)
        # only allow hover effects when no popup is open
        hover = self.game_state == "levels"
        # draw each of the 20 level buttons
        for i, button in enumerate(self.level_buttons):
            # use white text for levels that exist
            if self.level_exists(i):
                text_color = WHITE
            else:
                text_color = SILVER
            self.draw_button(button, str(i + 1), 36, text_color, hover)
        # allow the player to return to the start screen
        self.draw_button(self.levels_back_button, "BACK", hover=hover)

    def draw_level_confirmation(self):
        # draw the level selector behind the popup
        self.draw_levels_screen()
        self.draw_popup(self.confirm_panel)
        # display the selected level and confirmation message
        self.draw_text(f"LEVEL {self.selected_level + 1}", 48, WHITE, WIDTH/2, 365)
        self.draw_text("Do you want to start at this level?", 30, WHITE, WIDTH/2, 465)
        # draw the confirmation buttons
        self.draw_button(self.yes_button, "YES")
        self.draw_button(self.no_button, "NO")

    def draw_missing_level(self):
        # draw the level selector behind the popup
        self.draw_levels_screen()
        self.draw_popup(self.confirm_panel)
        # tell the player that the selected level does not exist
        self.draw_text("This level does not exist yet.", 32, WHITE, WIDTH/2, 410)
        self.draw_text("Please select another level.", 30, WHITE, WIDTH/2, 460)
        # allow the player to close the popup
        self.draw_button(self.ok_button, "OK")

    def draw_pause_screen(self):
        # display the current level behind the popup
        self.draw_game()
        self.draw_popup(self.pause_panel)
        # display the pause menu's title
        self.draw_text("GAME PAUSED", 56, WHITE, WIDTH/2, 255)
        # draw the pause menu's buttons
        self.draw_button(self.resume_button, "RESUME GAME")
        self.draw_button(self.restart_level_button, "RESTART LEVEL")
        self.draw_button(self.restart_game_button, "RESTART GAME")
        self.draw_button(self.menu_button, "MAIN MENU")
        self.draw_button(self.cancel_button, "CANCEL")

    def draw_menu_confirmation(self):
        # draw the screen that was open before the confirmation popup
        if self.previous_state == "paused":
            self.draw_game()
        elif self.previous_state == "level_complete":
            self.draw_level_complete_screen()
        elif self.previous_state == "game_over":
            self.draw_game_over_screen()
        # draw the confirmation popup
        self.draw_popup(self.confirm_panel)
        # warn the player that returning to the menu resets progress
        self.draw_text("Returning to the menu will reset", 32, WHITE, WIDTH/2, 390)
        self.draw_text("all progress from this run", 32, WHITE, WIDTH/2, 435)
        self.draw_text("Do you wish to continue?", 30, WHITE, WIDTH/2, 490)
        # draw the confirmation buttons
        self.draw_button(self.yes_button, "YES")
        self.draw_button(self.no_button, "NO")

    def has_incomplete_player(self):
        # check whether player 1 is incomplete
        if self.player.incomplete:
            return True
        # check whether player 2 is incomplete
        if self.player_count == 2:
            return self.player2.incomplete
        return False

    def get_final_results_stage(self):
        # account for the base score, earned score, and total score
        final_stage = 3
        # add an animation stage once coins have been introduced
        if self.show_coins():
            final_stage += 1
        # add an animation stage for incomplete penalties
        if self.has_incomplete_player():
            final_stage += 1
        return final_stage
    
    def get_results_stage(self):
        # wait before displaying the results
        if self.results_elapsed < RESULTS_INTRO_DELAY:
            return -1
        # calculate the time since the results first appeared
        elapsed = self.results_elapsed - RESULTS_INTRO_DELAY
        # determine which part of the results animation is visible
        stage = int(elapsed // RESULTS_ANIMATION_INTERVAL)
        # prevent the animation from advancing beyond its final stage
        return min(stage, self.get_final_results_stage())
    
    def draw_level_results(self, player, total_score, x, player_color):
        # determine which part of the calculation should be visible
        stage = self.get_results_stage()
        # determine which mechanics and penalties should be displayed
        has_penalty = self.has_incomplete_player()
        show_coins = self.show_coins()
        show_hearts = self.show_hearts()
        # display the player's remaining hearts
        if show_hearts:
            self.draw_hearts(player, x, 255, self.results_heart_images)
        # display the player's actual elapsed time
        self.draw_text(f"TIME: {self.format_time(player.elapsed_time)}", 30, WHITE, x, 285)
        # display the time penalty for incomplete players
        if player.incomplete:
            self.draw_text(f"TIME PENALTY: +{INCOMPLETE_TIME_PENALTY}s", 22, INCOMPLETE_COLOR, x, 320)
        # position the calculation based on the visible elements
        if has_penalty:
            coins_y = 350
            base_y = 390
            multiplier_y = 465
            line_y = 610
            earned_y = 625
            total_y = 675
        elif show_coins:
            coins_y = 325
            base_y = 390
            multiplier_y = 480
            line_y = 570
            earned_y = 585
            total_y = 650
        else:
            coins_y = 0
            base_y = 390
            multiplier_y = 0
            line_y = 500
            earned_y = 520
            total_y = 610
        # display the player's collected coins
        if show_coins:
            self.draw_text(f"COINS: {player.coins:06d}", 30, WHITE, x, coins_y)
        # reveal the base score calculated from the player's time
        if stage >= 1:
            self.draw_text("TIME-BASED SCORE", 22, WHITE, x, base_y)
            self.draw_text(f"{player.base_score:.2f}", 40, WHITE, x, base_y + 25)
        # reveal the coin multiplier
        if show_coins and stage >= 2:
            self.draw_text("COIN MULTIPLIER", 22, WHITE, x, multiplier_y)
            self.draw_text(f"x {player.coin_multiplier:.2f}", 40, GOLD, x, multiplier_y + 25)
        # determine when the remaining calculation stages should appear
        penalty_stage = 3 if show_coins else 2
        earned_stage = self.get_final_results_stage() - 1
        total_stage = self.get_final_results_stage()
        # reveal the additional multiplier for incomplete players
        if stage >= penalty_stage and player.incomplete:
            self.draw_text("INCOMPLETE PENALTY", 22, INCOMPLETE_COLOR, x, 540)
            self.draw_text(f"x {1 - INCOMPLETE_SCORE_PENALTY:.2f}", 40, INCOMPLETE_COLOR, x, 565)
        # reveal the multiplication line and level score
        if stage >= earned_stage:
            pg.draw.line(self.screen, WHITE, (x - 125, line_y), (x + 125, line_y), 3)
            self.draw_text(f"+{player.level_score:06d}", 42, GOLD, x, earned_y)
        # reveal the player's cumulative score
        if stage >= total_stage:
            self.draw_text("TOTAL SCORE", 24, WHITE, x, total_y)
            self.draw_text(f"{total_score:06d}", 36, player_color, x, total_y + 30)
    
    def draw_player_result_status(self, player, x):
        # only display individual statuses when someone is incomplete
        if not self.has_incomplete_player():
            return
        # distinguish incomplete players from finished players
        if player.incomplete:
            self.draw_text("INCOMPLETE", 24, INCOMPLETE_COLOR, x, 225)
        else:
            self.draw_text("FINISHED", 24, GOLD, x, 225)
    
    def draw_level_complete_screen(self):
        # draw the menu background
        self.draw_menu_background()
        # wait before displaying the completion title and results
        if self.get_results_stage() == -1:
            return
        # determine the title based on the level outcome
        level_number = self.current_level + 1
        if self.has_incomplete_player():
            if self.player_count == 1:
                title = f"LEVEL {level_number} INCOMPLETE!"
            else:
                title = f"LEVEL {level_number} RESULTS"
        else:
            title = f"LEVEL {level_number} COMPLETE!"
        # display the results screen title
        self.draw_text(title, 48, WHITE, WIDTH/2, 110)
        # display the single player results
        if self.player_count == 1:
            self.draw_level_results(self.player, self.score, WIDTH/2, WHITE)
        # display both players' results in multiplayer
        else:
            # adjust player label positions if penalties are displayed
            if self.has_incomplete_player():
                label_y = 185
            else:
                label_y = 215
            # display player 2's results on the left
            self.draw_text("PLAYER 2", 36, PLAYER2_COLOR, WIDTH/4, label_y)
            self.draw_player_result_status(self.player2, WIDTH/4)
            self.draw_level_results(
                self.player2, self.score2, WIDTH/4, PLAYER2_COLOR)
            # display player 1's results on the right
            self.draw_text("PLAYER 1", 36, PLAYER1_COLOR, WIDTH*3/4, label_y)
            self.draw_player_result_status(self.player, WIDTH*3/4)
            self.draw_level_results(self.player, self.score, WIDTH*3/4, PLAYER1_COLOR)
        # only allow hover effects when no popup is open
        hover = self.game_state == "level_complete"
        # reveal the buttons once the score calculation is complete
        if self.get_results_stage() >= self.get_final_results_stage():
            self.draw_button(self.continue_button, "CONTINUE", hover=hover)
            self.draw_button(self.replay_button, "REPLAY LEVEL", hover=hover)
            self.draw_button(self.complete_menu_button, "MAIN MENU", hover=hover)

    def get_run_stat_rows(self, player_number):
        # retrieve the selected player's statistics
        stats = self.run_stats[player_number]
        # only count levels containing spikes toward flawless levels
        flawless = (f"{stats['flawless']} / {self.hazard_levels_played}" if self.hazard_levels_played > 0 else "N/A")
        # format each statistic for the completion screen
        return [
            ("COMPLETION TIME", self.format_time(stats["time"])),
            ("COINS COLLECTED", str(stats["coins"])),
            ("INCOMPLETE LEVELS", f"{stats['incomplete']} / {self.levels_played}"),
            ("HEARTS LOST", str(stats["hearts_lost"])),
            ("FLAWLESS LEVELS", flawless),
            ("TOTAL JUMPS", str(stats["jumps"]))
        ]
    
    def draw_game_over_screen(self):
        # draw the menu background and completion title
        self.draw_menu_background()
        self.draw_text("GAME COMPLETE!", 64, WHITE, WIDTH/2, 75)
        # highlight a new record on the final results screen
        high_score_label = "NEW HIGH SCORE!" if self.new_high_score else "HIGH SCORE:"
        high_score_color = GOLD if self.new_high_score else WHITE
        high_score_text = f"{high_score_label} {self.get_high_score():06d}"
        # display the single player final scores
        if self.player_count == 1:
            self.draw_text(f"FINAL SCORE: {self.score:06d}", 44, GOLD, WIDTH/2, 175)
            self.draw_text(high_score_text, 30, high_score_color, WIDTH/2, 240)
        # display the multiplayer final scores
        else:
            self.draw_text("PLAYER 2", 36, PLAYER2_COLOR, WIDTH/4, 165)
            self.draw_text(f"{self.score2:06d}", 48, PLAYER2_COLOR, WIDTH/4, 215)
            self.draw_text("PLAYER 1", 36, PLAYER1_COLOR, WIDTH*3/4, 165)
            self.draw_text(f"{self.score:06d}", 48, PLAYER1_COLOR, WIDTH*3/4, 215)
            # determine which player won
            if self.score > self.score2:
                winner_text = "PLAYER 1 WINS!"
            elif self.score2 > self.score:
                winner_text = "PLAYER 2 WINS!"
            else:
                winner_text = "IT'S A TIE!"
            self.draw_text(winner_text, 44, GOLD, WIDTH/2, 280)
            self.draw_text(high_score_text, 30, high_score_color, WIDTH/2, 335)
        # display the run statistics
        self.draw_text("RUN STATISTICS", 40, WHITE, WIDTH/2, 390)
        rows1 = self.get_run_stat_rows(1)
        rows2 = self.get_run_stat_rows(2)
        # display each statistic
        for i, (label, value1) in enumerate(rows1):
            y = 445 + i * 45
            # display single player statistics in two columns
            if self.player_count == 1:
                self.draw_text(label, 28, WHITE, 270, y)
                self.draw_text(value1, 30, WHITE, 585, y)
            # display multiplayer statistics side by side
            else:
                self.draw_text(rows2[i][1], 30, PLAYER2_COLOR, 150, y)
                self.draw_text(label, 28, WHITE, WIDTH/2, y)
                self.draw_text(value1, 30, PLAYER1_COLOR, 650, y)
        # display the statistics shared by both players
        pg.draw.line(self.screen, WHITE, (100, 720), (700, 720), 2)
        self.draw_text(f"LEVEL RESETS: {self.level_resets}", 32, WHITE, WIDTH/2, 740)
        self.draw_text(f"TOTAL PLAYTIME: {self.format_time(self.total_playtime)}", 32, WHITE, WIDTH/2, 785)
        # allow the players to return to the main menu
        self.back_button.y = 870
        self.draw_button(self.back_button, "RETURN TO HOME", 30, hover=self.game_state == "game_over")

    def get_high_score(self):
        # return the saved record for the current game mode
        if self.player_count == 2:
            return self.high_score_multi
        return self.high_score_single

    def save_high_score(self):
        # only completed runs that started at level 1 can set records
        if not self.high_score_eligible or not self.game_completed or self.game_state != "game_over":
            return
        # multiplayer records use the highest individual score
        if self.player_count == 2:
            new_score = max(self.score, self.score2)
            if new_score > self.high_score_multi:
                with open(self.multi_save_file, 'w') as file:
                    file.write(str(new_score))
                self.high_score_multi = new_score
                self.new_high_score = True
        else:
            new_score = self.score
            if new_score > self.high_score_single:
                with open(self.single_save_file, 'w') as file:
                    file.write(str(new_score))
                self.high_score_single = new_score
                self.new_high_score = True
    
    def open_completion_screen(self, skip_animation=False):
        # determine whether the score animation should be skipped
        if skip_animation:
            self.results_elapsed = (RESULTS_INTRO_DELAY + RESULTS_ANIMATION_INTERVAL * self.get_final_results_stage())
        else:
            self.results_elapsed = 0
        # reset the completion transition
        self.completion_start = None
        # reset the double enter detector if the animation was skipped
        if skip_animation:
            self.last_enter_press = None
        # display the completed level's score calculation
        self.game_state = "level_complete"
    
    def update_tutorial(self):
        # only check for movement if the tutorial has not started fading
        if self.tutorial_message is None or self.tutorial_start is not None:
            return
        # check whether either player has pressed a movement key
        keys = pg.key.get_pressed()
        if (keys[pg.K_LEFT] or keys[pg.K_RIGHT] or keys[pg.K_UP] or keys[pg.K_a] or keys[pg.K_d] or keys[pg.K_w]):
            self.tutorial_start = self.active_time
    
    def get_portal_activations(self):
        # create a dictionary of portals and their activating players
        activations = {}
        # get the players currently in the game
        players = [self.player]
        if self.player_count == 2:
            players.append(self.player2)
        # retrieve each player's portal activation progress
        for player in players:
            progress = player.get_portal_activation_progress()
            if progress is not None:
                portal = player.activating_portal
                if portal not in activations:
                    activations[portal] = []
                activations[portal].append((player, progress))
        return activations
    
    def update_portal_brightness(self):
        # retrieve the current portal activations
        activations = self.get_portal_activations()
        # update the brightness of each exit portal
        for portal in self.all_portals:
            players = activations.get(portal, [])
            # account for both activation progress and feedback opacity
            progress = max((progress * player.get_portal_activation_opacity() for player, progress in players), default=0)
            portal.apply_activation_brightness(progress)
    
    def update(self):
        # only update sprites while the player is playing
        if self.game_state == "playing":
            # advance the active gameplay clock
            self.active_time += self.animation_dt
            # count active playtime, including attempts that are later reset
            if self.completion_start is None:
                self.total_playtime += self.animation_dt
            # update the tutorial message
            self.update_tutorial()
            # update all sprites, including both players
            self.all_sprites.update()
            # check whether player 1 is finished or incomplete
            level_finished = self.player.finished or self.player.incomplete
            # check whether both players are finished or incomplete
            if self.player_count == 2:
                player2_done = self.player2.finished or self.player2.incomplete
                level_finished = level_finished and player2_done
            # begin the completion transition once everyone has finished
            if level_finished:
                if self.completion_start is None:
                    self.completion_start = self.active_time
                # calculate how long the transition has been playing
                elapsed = self.active_time - self.completion_start
                # calculate the total duration of the transition
                duration = COMPLETION_DELAY + IRIS_DURATION + IRIS_HOLD + IRIS_FADE
                # display the results once the transition finishes
                if elapsed >= duration:
                    self.open_completion_screen()
            # update portal brightness after checking level completion
            self.update_portal_brightness()
        # advance the score calculation animation
        elif self.game_state == "level_complete":
            duration = (RESULTS_INTRO_DELAY + RESULTS_ANIMATION_INTERVAL * self.get_final_results_stage())
            if self.results_elapsed < duration:
                self.results_elapsed += self.dt * 1000
                self.results_elapsed = min(self.results_elapsed, duration)

    def get_flash_color(self, flash_start, normal_color, flash_color):
        # use the normal color if no milestone has been reached
        if flash_start is None:
            return normal_color
        # determine how long the animation has been flashing
        elapsed = self.active_time - flash_start
        # calculate which part of the flashing animation is active
        interval = int(elapsed // FLASH_INTERVAL)
        # alternate between the flash color and the normal color
        if interval < FLASH_COUNT * 2:
            if interval % 2 == 0:
                return flash_color
        return normal_color

    def format_time(self, elapsed_time):
        # convert milliseconds into minutes, seconds, and hundredths
        hundredths = int(elapsed_time // 10)
        minutes = hundredths // 6000
        seconds = (hundredths // 100) % 60
        hundredths = hundredths % 100
        # format the timer as MM:SS.ss
        return f"{minutes:02d}:{seconds:02d}.{hundredths:02d}"

    def get_timer_color(self, player):
        # keep the timer muted orange if the player is incomplete
        if player.incomplete:
            return INCOMPLETE_COLOR
        # keep the timer gold after the player finishes
        if player.finished:
            return GOLD
        # flash orange when the player reaches a time milestone
        return self.get_flash_color(player.timer_flash_start, WHITE, TIMER_FLASH_COLOR)

    def get_coin_color(self, player):
        # keep the coin count muted orange if the player is incomplete
        if player.incomplete:
            return INCOMPLETE_COLOR
        # keep the coin count gold after the player finishes
        if player.finished:
            return GOLD
        # flash gold when the player reaches a coin milestone
        return self.get_flash_color(player.coin_flash_start, WHITE, GOLD)

    def draw_hearts(self, player, x, y, images):
        # get the dimensions of each heart
        heart_width = images[0].get_width()
        # calculate the total width of the heart display
        total_width = (PLAYER_MAX_HEALTH * heart_width + (PLAYER_MAX_HEALTH - 1) * HEART_SPACING)
        # center the heart display horizontally
        start_x = x - total_width / 2
        # select the full heart color based on the player
        if player.player_number == 1:
            full_heart = images[0]
        else:
            full_heart = images[1]
        empty_heart = images[2]
        # draw the full and empty hearts
        for i in range(PLAYER_MAX_HEALTH):
            if i < player.health:
                image = full_heart
            else:
                image = empty_heart
            heart_x = start_x + i * (heart_width + HEART_SPACING)
            self.screen.blit(image, (int(heart_x), y))
    
    def draw_player_hud(self, player, x, player_color):
        # determine the timer and coin colors
        timer_color = self.get_timer_color(player)
        coin_color = self.get_coin_color(player)
        # determine the positions of the HUD elements
        if self.show_hearts():
            status_y = 3
            timer_y = 23
            coins_y = 50
        elif self.show_coins():
            status_y = 8
            timer_y = 30
            coins_y = 60
        else:
            status_y = 15
            timer_y = 44
            coins_y = 0
        # display the player's current completion status
        if player.incomplete:
            self.draw_text(f"P{player.player_number} INCOMPLETE!", 21, player_color, x, status_y)
        elif player.finished:
            self.draw_text(f"P{player.player_number} FINISHED!", 21, player_color, x, status_y)
        else:
            self.draw_text(f"PLAYER {player.player_number}", 21, player_color, x, status_y)
        # display the player's timer
        self.draw_text(self.format_time(player.elapsed_time), 28, timer_color, x, timer_y)
        # display the coin count once coins have been introduced
        if self.show_coins():
            self.draw_text(f"COINS: {player.coins:06d}", 21, coin_color, x, coins_y)
        # display hearts once spikes have been introduced
        if self.show_hearts():
            self.draw_hearts(player, x, 73, self.multi_heart_images)

    def show_coins(self):
        # check whether coins have been introduced
        return self.current_level + 1 >= COINS_UNLOCK_LEVEL

    def show_hearts(self):
        # check whether hearts have been introduced
        return self.current_level + 1 >= HEARTS_UNLOCK_LEVEL
    
    def draw_hud(self):
        # draw the pause and sound buttons
        self.draw_pause_button()
        self.draw_sound_button()
        # draw the single player HUD
        if self.player_count == 1:
            # determine the timer and coin colors
            timer_color = self.get_timer_color(self.player)
            coin_color = self.get_coin_color(self.player)
            # determine the horizontal positions of the HUD elements
            if self.show_coins():
                high_score_x = 175
                timer_x = WIDTH / 2
            else:
                high_score_x = WIDTH / 3
                timer_x = WIDTH * 2 / 3
            # determine the vertical positions of the HUD elements
            if self.show_hearts():
                level_y = 4
                timer_y = 29
            else:
                level_y = 15
                timer_y = 44
            # display the high score
            self.draw_text("HIGH SCORE", 22, WHITE, high_score_x, 15)
            self.draw_text(f"{self.get_high_score():06d}", 30, WHITE, high_score_x, 44)
            # display the level number and timer
            self.draw_text(f"LEVEL: {self.current_level + 1}", 24, WHITE, timer_x, level_y)
            self.draw_text(self.format_time(self.player.elapsed_time), 32, timer_color, timer_x, timer_y)
            # display the player's remaining hearts
            if self.show_hearts():
                self.draw_hearts(self.player, timer_x, 67, self.single_heart_images)
            # display the coin count
            if self.show_coins():
                self.draw_text("COINS", 22, WHITE, 625, 15)
                self.draw_text(f"{self.player.coins:06d}", 30, coin_color, 625, 44)
        # draw the multiplayer HUD
        else:
            # display player 2 on the left
            self.draw_player_hud(self.player2, 175, PLAYER2_COLOR)
            # display the level number and high score in the middle
            self.draw_text(f"LEVEL: {self.current_level + 1}", 24, WHITE, WIDTH/2, 12)
            self.draw_text(f"HIGH SCORE: {self.get_high_score():06d}", 22, WHITE, WIDTH/2, 49)
            # display player 1 on the right
            self.draw_player_hud(self.player, 625, PLAYER1_COLOR)

    def get_iris_target(self):
        # determine the target tile's row and column
        target_col = self.last_exit_rect.x // TILESIZE
        target_row = self.last_exit_rect.y // TILESIZE
        # determine whether the iris is focusing on an exit portal
        is_portal_target = any(portal.rect == self.last_exit_rect for portal in self.all_portals)
        # get the dimensions of the level
        rows = len(self.map.data)
        cols = len(self.map.data[0])
        # keep track of the best possible opening
        best_position = None
        best_score = None
        # check all four openings containing the target tile
        for row in (target_row, target_row - 1):
            for col in (target_col, target_col - 1):
                # skip openings outside the level
                if row < 0 or col < 0:
                    continue
                if row + 1 >= rows or col + 1 >= cols:
                    continue
                # count unwanted tiles inside the opening
                boundary_walls = 0
                interior_walls = 0
                # check each of the four tiles
                for y in range(row, row + 2):
                    for x in range(col, col + 2):
                        tile = self.map.data[y][x]
                        # check whether the tile is on the level boundary
                        on_edge = (x == 0 or x == cols - 1 or y == 0 or y == rows - 1)
                        # prioritize avoiding boundary walls and HUD tiles
                        if tile == 'H' or (tile == '1' and on_edge):
                            boundary_walls += 1
                        # count interior wall tiles separately
                        elif tile == '1':
                            interior_walls += 1
                # compare the opening with the current best option
                # prefer including the space above an activated portal
                bar_clipped = int(is_portal_target and row == target_row)
                # prioritize avoiding boundary walls and preserving the progress bar
                score = (boundary_walls, bar_clipped, interior_walls)
                if best_score is None or score < best_score:
                    best_score = score
                    best_position = (col * TILESIZE, row * TILESIZE)
        # return the best opening
        if best_position is not None:
            return best_position
        # use the original positioning if no valid opening exists
        target_x = max(0, min(self.last_exit_rect.x, WIDTH - TILESIZE * 2))
        target_y = max(0, min(self.last_exit_rect.y, HEIGHT - TILESIZE * 2))
        return target_x, target_y
    
    def draw_completion_transition(self):
        # do not draw the transition before everyone has finished
        if self.completion_start is None:
            return
        # calculate the time since the completion delay ended
        elapsed = self.active_time - self.completion_start
        elapsed -= COMPLETION_DELAY
        # leave the entire screen visible during the initial delay
        if elapsed < 0:
            return
        # calculate how far the iris animation has progressed
        progress = min(1, elapsed / IRIS_DURATION)
        # gradually slow down the animation as it approaches the portal
        progress = 1 - (1 - progress) ** 2
        # determine the size of the final 2x2 tile opening
        opening_size = TILESIZE * 2
        # find the best opening around the portal or fatal spike
        target_x, target_y = self.get_iris_target()
        # calculate the four edges of the shrinking opening
        left = int(target_x * progress)
        top = int(target_y * progress)
        right = int(WIDTH + (target_x + opening_size - WIDTH) * progress)
        bottom = int(HEIGHT + (target_y + opening_size - HEIGHT) * progress)
        # cover the area above the opening
        pg.draw.rect(self.screen, BLACK, (0, 0, WIDTH, top))
        # cover the area below the opening
        pg.draw.rect(self.screen, BLACK, (0, bottom, WIDTH, HEIGHT - bottom))
        # cover the area to the left of the opening
        pg.draw.rect(self.screen, BLACK, (0, top, left, bottom - top))
        # cover the area to the right of the opening
        pg.draw.rect(self.screen, BLACK, (right, top, WIDTH - right, bottom - top))
        # check whether the screen should fade into the menu background
        fade_elapsed = elapsed - IRIS_DURATION - IRIS_HOLD
        if fade_elapsed > 0:
            # calculate the opacity of the menu background
            opacity = min(255, int(255 * fade_elapsed / IRIS_FADE))
            # save the current gameplay screen
            gameplay_screen = self.screen.copy()
            # draw the existing animated menu background
            self.draw_menu_background()
            # save the menu background and apply transparency
            menu_screen = self.screen.copy()
            menu_screen.set_alpha(opacity)
            # draw the menu background over the gameplay screen
            self.screen.blit(gameplay_screen, (0, 0))
            self.screen.blit(menu_screen, (0, 0))
    
    def draw_hitboxes(self):
        # display the player's physical and damage hitboxes
        players = [self.player]
        if self.player_count == 2:
            players.append(self.player2)
        for player in players:
            pg.draw.rect(self.screen, CYAN, player.hit_rect, 1)
            pg.draw.rect(self.screen, RED, player.damage_rect, 1)
        # display the spike damage hitboxes
        for spike in self.all_spikes:
            for hit_rect in spike.hit_rects:
                pg.draw.rect(self.screen, RED, hit_rect, 1)
        # display the exit portal hitboxes
        for portal in self.all_portals:
            pg.draw.rect(self.screen, PURPLE, portal.hit_rect, 1)
        # display the coin collection rectangles
        for coin in self.all_coins:
            pg.draw.rect(self.screen, GOLD, coin.rect, 1)
    
    def draw_tutorial(self):
        # do not display a tutorial during the completion sequence
        if self.tutorial_message is None or self.completion_start is not None:
            return
        opacity = 255
        # calculate the opacity after the first movement input
        if self.tutorial_start is not None:
            elapsed = self.active_time - self.tutorial_start
            if elapsed >= TUTORIAL_DELAY + TUTORIAL_FADE_DURATION:
                return
            if elapsed >= TUTORIAL_DELAY:
                progress = (elapsed - TUTORIAL_DELAY) / TUTORIAL_FADE_DURATION
                opacity = int(255 * (1 - progress))
        # retrieve the tutorial's position for the current level
        tutorial_y = TUTORIAL_POSITIONS.get(self.current_level + 1, TUTORIAL_Y)
        # draw the tutorial message
        self.draw_text(self.tutorial_message, TUTORIAL_FONT_SIZE, TUTORIAL_COLOR, WIDTH / 2, tutorial_y, opacity)
    
    def draw_portal_progress(self):
        # retrieve the current portal activations
        activations = self.get_portal_activations()
        # draw progress bars for each activating player
        for portal, players in activations.items():
            for player, progress in players:
                # select the player's progress bar color
                if player.player_number == 1:
                    color = PLAYER1_COLOR
                else:
                    color = PLAYER2_COLOR
                # center the progress bar above the portal
                x = portal.rect.centerx - PORTAL_BAR_WIDTH // 2
                # keep each player's bar in a consistent position
                lane = player.player_number - 1
                y = portal.rect.top - ((PORTAL_BAR_HEIGHT + PORTAL_BAR_GAP) * (lane + 1))
                # create a separate surface for the progress bar
                bar_surface = pg.Surface((PORTAL_BAR_WIDTH, PORTAL_BAR_HEIGHT))
                # create the progress bar rectangle
                bar = bar_surface.get_rect()
                # draw the background and border
                bar_surface.fill(PORTAL_BAR_BACKGROUND)
                pg.draw.rect(bar_surface, BLACK, bar, PORTAL_BAR_BORDER)
                # calculate the available space inside the border
                inner_width = PORTAL_BAR_WIDTH - PORTAL_BAR_BORDER * 2
                inner_height = PORTAL_BAR_HEIGHT - PORTAL_BAR_BORDER * 2
                # calculate how much of the progress bar should be filled
                fill_width = int(inner_width * progress)
                # draw the filled portion of the progress bar
                if fill_width > 0:
                    pg.draw.rect(bar_surface, color, (PORTAL_BAR_BORDER, PORTAL_BAR_BORDER, fill_width, inner_height))
                # apply the player's current feedback opacity
                opacity = player.get_portal_activation_opacity()
                bar_surface.set_alpha(int(255 * opacity))
                # draw the progress bar above the portal
                self.screen.blit(bar_surface, (x, y))
    
    def draw_game(self):
        # draw the background and all sprites
        self.screen.fill(BGCOLOR)
        self.all_sprites.draw(self.screen)
        # draw portal activation progress bars
        self.draw_portal_progress()
        # display the hitboxes when debugging is enabled
        if SHOW_HITBOXES:
            self.draw_hitboxes()
        # draw the HUD on top of the sprites
        self.draw_hud()
        # draw the tutorial message
        self.draw_tutorial()
        # draw the level completion transition over the game
        self.draw_completion_transition()

    def draw(self):
        # draw the correct screen based on the current game state
        if self.game_state == "start":
            self.draw_start_screen()
        elif self.game_state == "how_to_play":
            self.draw_how_to_play()
        elif self.game_state == "select_players":
            self.draw_player_selection()
        elif self.game_state == "levels":
            self.draw_levels_screen()
        elif self.game_state == "confirm_level":
            self.draw_level_confirmation()
        elif self.game_state == "missing_level":
            self.draw_missing_level()
        elif self.game_state == "playing":
            self.draw_game()
        elif self.game_state == "paused":
            self.draw_pause_screen()
        elif self.game_state == "confirm_menu":
            self.draw_menu_confirmation()
        elif self.game_state == "level_complete":
            self.draw_level_complete_screen()
        elif self.game_state == "game_over":
            self.draw_game_over_screen()
        # update the display
        pg.display.flip()

# create and run the game when this file is run directly
if __name__ == "__main__":
    g = Game()
    g.run()
    pg.quit()