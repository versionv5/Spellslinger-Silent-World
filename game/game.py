import resource

import arcade
import math
import random
from opensimplex import OpenSimplex

class Game(arcade.Window):
    
    def __init__(self):
        
        super().__init__(1280, 840, "Spellslinger")
        
        self.camera = arcade.Camera2D()
        self.ui_camera = arcade.Camera2D()
        self.deadzone_width = 320
        self.deadzone_height = 210
        self.deadzone_range_x = self.deadzone_width / 2
        self.deadzone_range_y = self.deadzone_height / 2

        self.spawn_x = 640
        self.spawn_y = 420

        self.game_over = False
        self.inventory_open = False

        self.player = Player(self.spawn_x, self.spawn_y)
        
        self.resource_count = 0
        self.resource_label = arcade.Text(
            f"Resources: {self.resource_count}",
            20,
            20,
            arcade.color.WHITE,
            18
        )
        
        self.biome_colors = [
            arcade.color.DARK_GREEN,
            arcade.color.PALE_GREEN,
            arcade.color.TAN,
            arcade.color.GRAY
        ]

        self.world_seed = 10000
        self.silence_radius = 1000

        self.noise = OpenSimplex(seed = self.world_seed)

        self.biome_settings = {
            "meadows": {
                "enemy_density": 2,
                "obstacle_density": 1,
                "structure_density": 1,
                "biome_color": arcade.color.PALE_GREEN
            },
    
            "forests": {
                "enemy_density": 1,
                "obstacle_density": 10,
                "structure_density": 1,
                "biome_color": arcade.color.DARK_GREEN
            },

            "wastelands": {
                "enemy_density": 3,
                "obstacle_density": 1,
                "structure_density": 2,
                "biome_color": arcade.color.TAN
            },
            "the_silence": {
                "enemy_density": 1,
                "obstacle_density": 2,
                "structure_density": 0,
                "biome_color": arcade.color.GRAY
            }
        }

        self.spellbook = {
            "spellstrike": {
                "damage": 10,
                "cooldown": 2.0,
                "projectile_speed": 500,
                "projectile_size": 20,
                "range": 800
            },
            "blast": {
                "damage": 30,
                "cooldown": 2.0,
                "projectile_speed": 350,
                "projectile_size": 30,
                "range": 700
            }
        }
        self.spell_cooldowns = {
            "spellstrike": 2.0,
            "blast": 2.0
        }
        self.projectiles = arcade.SpriteList()

        self.enemy_spawn_timer = 0
        self.enemy_objects = []

        self.enemy_tome = {
            "basic_enemy": {
                "health": 20,
                "speed": 200,
                "priority": 1
            },
            #experimental
            "wrathful": {
                "health": 10,
                "speed": 400,
                "priority": 2
            }
        }

        self.obstacle_types = {
            "rock": {
                "health": 25,
                "resource": "stone",
                "priority": 0,
                "color": arcade.color.DARK_GRAY
            },
            "tree": {
                "health": 15,
                "resource": "wood",
                "priority": 0,
                "color": arcade.color.LIGHT_BROWN
            },
            "reeds": {
                "health": 10,
                "resource": "papyrus",
                "priority": 0,
                "color": arcade.color.LIGHT_GREEN
            },
            "node": {
                "health": 20,
                "resource": "clay",
                "priority": 0,
                "color": arcade.color.DARK_TAN
            }
        }

        self.resources = {
            "stone": {
                "color": arcade.color.DARK_GRAY,
                "count": 0
            },
            "wood": {
                "color": arcade.color.LIGHT_BROWN,
                "count": 0
            },
            "clay": {
                "color": arcade.color.DARK_TAN,
                "count": 0
            },
            "papyrus": {
                "color": arcade.color.LIGHT_GREEN,
                "count": 0
            },
            "mana": {
                "color": arcade.color.BLUE_GRAY,
                "count": 0
            }

        }

        self.wood_count = arcade.Text(
            f"Wood: 0",
            self.width / 5,
            self.height / 2,
            arcade.color.WHITE,
            24,
            anchor_x = "center",
            anchor_y = "center"
        )
        self.stone_count = arcade.Text(
            f"Stone: 0",
            self.width * 2 / 5,
            self.height / 2,
            arcade.color.WHITE,
            24,
            anchor_x = "center",
            anchor_y = "center"
        )
        self.clay_count = arcade.Text(
            f"Clay: 0",
            self.width * 3 / 5,
            self.height / 2,
            arcade.color.WHITE,
            24,
            anchor_x = "center",
            anchor_y = "center"
        )
        self.papyrus_count = arcade.Text(
            f"Papyrus: 0",
            self.width * 4 / 5,
            self.height / 2,
            arcade.color.WHITE,
            24,
            anchor_x = "center",
            anchor_y = "center"
        )
        self.mana_count = arcade.Text(
            f"Mana: 0",
            self.width / 2,
            self.height * 3 / 4,
            arcade.color.BLUE_GRAY,
            24,
            anchor_x = "center",
            anchor_y = "center"
        )
        self.terrain = arcade.SpriteList()
        self.generated_chunks = set()
        self.generated_resources = arcade.SpriteList()
        self.unresources = arcade.SpriteList()
        self.enemies = arcade.SpriteList()
        self.generated_obstacles = arcade.SpriteList()
        self.obstacle_objects = []

        self.targetables = []
        
    def get_chunk(self, world_x, world_y):
        
        chunk_x = math.floor(world_x / 500)
        chunk_y = math.floor(world_y / 500)
        
        return chunk_x, chunk_y

    def get_noise(self, world_x, world_y):
        value = self.noise.noise2(
            world_x * 0.0003,
            world_y * 0.0003
        )
        return (value + 1) / 2
    
    def get_biome(self, world_x, world_y):
        distance_x = world_x - self.spawn_x
        distance_y = world_y - self.spawn_y
        distance_vector = math.sqrt(distance_x ** 2 + distance_y ** 2)
        if distance_vector <= self.silence_radius:
            return "the_silence"
        else:
            noise_value = self.get_noise(world_x, world_y)

            if noise_value <= 0.3:
                return "meadows"
            elif noise_value <= .7:
                return "forests"
            else:
                return "wastelands"
    
    def generate_chunk(self, chunk_x, chunk_y):
        
        for row in range(10):
            for column in range(10):
                world_x = chunk_x * 500 + column * 50 + 25
                world_y = chunk_y * 500 + row * 50 + 25
                biome = self.get_biome(world_x, world_y)
                color = self.biome_settings[biome]["biome_color"]

                square = arcade.SpriteSolidColor(
                    50,
                    50,
                    world_x,
                    world_y,
                    color
                )
                
                self.terrain.append(square)
                self.generate_obstacle(world_x, world_y)

    def on_key_press(self, key, modifiers):
        self.player.on_key_press(key, modifiers)

        if key == arcade.key.E:

            if not self.inventory_open:
                self.open_inventory()

            elif self.inventory_open:
                self.close_inventory()

    def on_mouse_press(self, x, y, button, modifiers):
        if button == arcade.MOUSE_BUTTON_LEFT:
            world_pos = self.camera.unproject((x, y))
            clicked_item = None
            closest_distance = float("inf")

            for t_object in self.targetables:
                sprite = t_object.enemy if isinstance(t_object, Enemy) else t_object.obstacle

                if (
                    sprite.left <= world_pos[0] <= sprite.right and
                    sprite.bottom <= world_pos[1] <= sprite.top
                ):
                    distance = math.dist(
                        (self.player.player_class[0].center_x, self.player.player_class[0].center_y),
                        (sprite.center_x, sprite.center_y)
                    )
                    if distance < closest_distance:
                        closest_distance = distance
                        clicked_item = t_object

            if clicked_item is not None:
                if clicked_item.priority >= 4:
                    clicked_item.priority = 0
                else:
                    clicked_item.priority += 1
                        
            
    def on_key_release(self, key, modifiers):
        self.player.on_key_release(key, modifiers)

    def generate_obstacle(self, world_x, world_y):
        biome = self.get_biome(world_x, world_y)
        density = self.biome_settings[biome]["obstacle_density"]
        
        if random.random() <= 0.01 * density:
            if biome == "forests":
                self.obstacle = Obstacle(
                    world_x,
                    world_y,
                    self.obstacle_types["tree"]["health"],
                    self.obstacle_types["tree"]["resource"],
                    self.obstacle_types["tree"]["priority"],
                    self.obstacle_types["tree"]["color"],
                    self
                )
                self.generated_obstacles.append(self.obstacle.obstacle)
                self.obstacle_objects.append(self.obstacle)
                self.targetables.append(self.obstacle)
            elif biome == "meadows":
                self.obstacle = Obstacle(
                    world_x,
                    world_y,
                    self.obstacle_types["rock"]["health"],
                    self.obstacle_types["rock"]["resource"],
                    self.obstacle_types["rock"]["priority"],
                    self.obstacle_types["rock"]["color"],
                    self
                )
                self.generated_obstacles.append(self.obstacle.obstacle)
                self.obstacle_objects.append(self.obstacle)
                self.targetables.append(self.obstacle)
            elif biome == "wastelands":
                self.obstacle = Obstacle(
                    world_x,
                    world_y,
                    self.obstacle_types["rock"]["health"],
                    self.obstacle_types["rock"]["resource"],
                    self.obstacle_types["rock"]["priority"],
                    self.obstacle_types["rock"]["color"],
                    self
                )
                self.generated_obstacles.append(self.obstacle.obstacle)
                self.obstacle_objects.append(self.obstacle)
                self.targetables.append(self.obstacle)
            elif biome == "the_silence":
                self.obstacle = Obstacle(
                    world_x,
                    world_y,
                    self.obstacle_types["rock"]["health"],
                    self.obstacle_types["rock"]["resource"],
                    self.obstacle_types["rock"]["priority"],
                    self.obstacle_types["rock"]["color"],
                    self
                )
                self.generated_obstacles.append(self.obstacle.obstacle)
                self.obstacle_objects.append(self.obstacle)
                self.targetables.append(self.obstacle)

    def generate_resource(self, world_x, world_y, resource_type):
        self.resource = arcade.SpriteSolidColor(
            20,
            20,
            world_x,
            world_y,
            self.resources[resource_type]["color"]
        )
        self.generated_resources.append(self.resource)

    def check_resource_pickup(self, delta_time):
        
        for resource in self.generated_resources:
            
            distance = math.dist(
                (
                    self.player.player_class[0].center_x,
                    self.player.player_class[0].center_y
                ),
                (resource.center_x, resource.center_y)
            )
            
            distance_x = self.player.player_class[0].center_x - resource.center_x
            distance_y = self.player.player_class[0].center_y - resource.center_y
            
            if distance <= 10:
                if resource.color == self.resources["stone"]["color"]:
                    self.resources["stone"]["count"] += 1
                elif resource.color == self.resources["wood"]["color"]:
                    self.resources["wood"]["count"] += 1
                elif resource.color == self.resources["clay"]["color"]:
                    self.resources["clay"]["count"] += 1
                elif resource.color == self.resources["papyrus"]["color"]:
                    self.resources["papyrus"]["count"] += 1
                elif resource.color == self.resources["mana"]["color"]:
                    self.resources["mana"]["count"] += 1
                self.unresources.append(resource)

            elif distance <= 125:
                resource.center_y += (
                    distance_y * 300 * delta_time / distance
                )
                resource.center_x += (
                    distance_x * 300 * delta_time / distance
                )
            
        for resource in self.unresources:    
            self.generated_resources.remove(resource)
            
        self.unresources.clear()

    def spawn_basic_enemy(self):
        spawn_zone_center_x = self.player.player_class[0].center_x
        spawn_zone_center_y = self.player.player_class[0].center_y

        offset_x = random.randint(-800, 800)
        offset_y = random.randint(-800, 800)

        x = spawn_zone_center_x + offset_x
        y = spawn_zone_center_y + offset_y

        spawn_location = math.dist(
            (
                self.player.player_class[0].center_x,
                self.player.player_class[0].center_y
            ),
            (x, y)
        )

        while spawn_location < 200:
            if arcade.check_for_collision_with_list(
                arcade.SpriteSolidColor(
                    30,
                    30,
                    x,
                    y,
                    arcade.color.RED
                ),
                self.generated_obstacles
            ):
                offset_x = random.randint(-800, 800)
                offset_y = random.randint(-800, 800)

                x = spawn_zone_center_x + offset_x
                y = spawn_zone_center_y + offset_y

                spawn_location = math.dist(
                    (
                        self.player.player_class[0].center_x,
                        self.player.player_class[0].center_y
                    ),
                    (x, y)
                )
            offset_x = random.randint(-800, 800)
            offset_y = random.randint(-800, 800)

            x = spawn_zone_center_x + offset_x
            y = spawn_zone_center_y + offset_y
    
            spawn_location = math.dist(
                (
                    self.player.player_class[0].center_x,
                    self.player.player_class[0].center_y
                ),
                (x, y)
            )
        
        self.enemy = Enemy(
            x,
            y,
            self.enemy_tome["basic_enemy"],
            self.enemy_tome["basic_enemy"]["health"],
            self.enemy_tome["basic_enemy"]["speed"],
            self.enemy_tome["basic_enemy"]["priority"],
            self
        )
        self.enemies.append(self.enemy.enemy)
        self.enemy_objects.append(self.enemy)
        self.targetables.append(self.enemy)

    def enemy_countdown(self, x, y):
        biome = self.get_biome(x, y)
        density = self.biome_settings[biome]["enemy_density"]

        if density > 0:
            if self.enemy_spawn_timer >= (5 / density):
                self.spawn_basic_enemy()
                self.enemy_spawn_timer = 0

    def cast_spell(self, delta_time):
        for spell in self.spell_cooldowns:
            self.spell_cooldowns[spell] = (
                max(0, self.spell_cooldowns[spell] - delta_time)
            )
        most_priority = 0
        closest_target = None
        closest_distance = float("inf")
        for t_object in self.targetables:
            if t_object.priority >= 0.1:
                if t_object.priority >= most_priority:
                    if t_object.priority > most_priority:
                        most_priority = t_object.priority
                        closest_distance = float("inf")
                    distance_x = (
                        self.player.player_class[0].center_x - t_object.center_x
                    )
                    distance_y = (
                        self.player.player_class[0].center_y - t_object.center_y
                    )
                    distance = math.hypot(distance_x, distance_y)
                    if distance < closest_distance:
                        closest_target = t_object
                        closest_distance = distance

#        for spell in self.equipped_spells:
#            if spell == "spellstrike":
        self.cast_spellstrike(closest_target, closest_distance)

    def cast_spellstrike(self, target, distance):
        if target is not None:
            if self.spell_cooldowns["spellstrike"] == 0:
                if distance <= self.spellbook["spellstrike"]["range"]:
                    self.spell_cooldowns["spellstrike"] = (
                        self.spellbook["spellstrike"]["cooldown"]
                    )
                    projectile = SpellProjectile(
                        self.player.player_class[0].center_x,
                        self.player.player_class[0].center_y,
                        self.spellbook["spellstrike"]["damage"],
                        self.spellbook["spellstrike"]["projectile_speed"],
                        self.spellbook["spellstrike"]["projectile_size"],
                        self.spellbook["spellstrike"]["range"],
                        target
                    )
                    self.projectiles.append(projectile)

    def cast_blast(self, enemy, distance):
        if enemy is not None:
            if self.spell_cooldowns["blast"] == 0:
                if distance <= self.spellbook["blast"]["range"]:
                    self.spell_cooldowns["blast"] = (
                        self.spellbook["blast"]["cooldown"]
                    )
                    projectile = SpellProjectile(
                        self.player.player_class[0].center_x,
                        self.player.player_class[0].center_y,
                        self.spellbook["blast"]["damage"],
                        self.spellbook["blast"]["projectile_speed"],
                        self.spellbook["blast"]["projectile_size"],
                        self.spellbook["blast"]["range"],
                        enemy
                    )
                    self.projectiles.append(projectile)

    def open_inventory(self):
        self.inventory_open = True

    def close_inventory(self):
        self.inventory_open = False

    def on_update(self, delta_time):

        if self.game_over: return

        if not self.inventory_open:

            self.player.on_update(delta_time, self.enemies, self.generated_obstacles)
        
            self.local_chunks = set()
        
            current_chunk = self.get_chunk(
                self.player.player_class[0].center_x,
                self.player.player_class[0].center_y
            )
        
            current_chunk_x, current_chunk_y = current_chunk
        
            for offset_x in range(-2, 2):
            
                for offset_y in range(-1, 2):
                
                    local_chunk_x = current_chunk_x + offset_x
                    local_chunk_y = current_chunk_y + offset_y
                    local_chunk = (local_chunk_x, local_chunk_y)
                    self.local_chunks.add(local_chunk)
                
            for local_chunk in self.local_chunks:
            
                if local_chunk not in self.generated_chunks:
                
                    self.generate_chunk(*local_chunk)
                    self.generated_chunks.add(local_chunk)
            
            camera_x, camera_y = self.camera.position
        
            self.player_offset_x = (
                self.player.player_class[0].center_x - camera_x
            )
        
            self.player_offset_y = (
                self.player.player_class[0].center_y - camera_y
            )

            deadzone = (
                self.player_offset_x ** 2 / self.deadzone_range_x ** 2
            ) + (
                self.player_offset_y ** 2 / self.deadzone_range_y ** 2
            )
            if deadzone > 1:
                camera_y += (
                    self.player_offset_y - self.player_offset_y / (
                        math.sqrt(deadzone)
                    )
                )

                camera_x += (
                    self.player_offset_x - self.player_offset_x / (
                        math.sqrt(deadzone)
                    )
                )

            self.camera.position = (camera_x, camera_y)

            self.check_resource_pickup(delta_time)

            self.enemy_spawn_timer += delta_time
            self.enemy_countdown(
                self.player.player_class[0].center_x,
                self.player.player_class[0].center_y
            )

            for enemy in self.enemy_objects.copy():
            
                enemy.on_update(
                    delta_time,
                    self.player.player_class[0].center_x,
                    self.player.player_class[0].center_y,
                    self.player.player_class[0],
                    self.enemies,
                    self.generated_obstacles,
                    self.player
                )

            self.cast_spell(delta_time)
            self.projectiles.update(
                self.obstacle_objects,
                self.enemy_objects,
                delta_time
            )
            if self.player.health <= 0:
                self.game_over = True

    def on_draw(self):

        health_width = 200 * max(0, min(100, self.player.health) / 100)
        
        self.clear(arcade.color.GRAY)
        self.camera.use()
        self.terrain.draw()
        self.generated_resources.draw()
        self.player.player_class.draw()
        self.projectiles.draw()
        self.generated_obstacles.draw()
        self.enemies.draw()
        for target in self.targetables:
            if target.priority > target.base_priority:
                sprite = target.enemy if isinstance(target, Enemy) else target.obstacle
                arcade.draw_rect_outline(
                    arcade.XYWH(
                        sprite.center_x,
                        sprite.center_y,
                        sprite.width + 8,
                        sprite.height + 8
                    ),
                    arcade.color.YELLOW,
                    border_width=3
                )
        self.ui_camera.use()
        arcade.draw_rect_filled(
            arcade.XYWH(
                120,
                self.height - 30,
                200,
                20
            ),
            arcade.color.BLACK
        )
        arcade.draw_rect_filled(
            arcade.XYWH(
                20 + health_width / 2,
                self.height - 30,
                health_width,
                20
            ),
            arcade.color.GREEN
        )
        if self.inventory_open:
            arcade.draw_rect_filled(
                arcade.XYWH(
                    self.width / 2,
                    self.height / 2,
                    self.width - 20,
                    self.height - 20
                ),
                (0, 0, 0, 150)
            )
            self.stone_count.text = f"Stone: {self.resources['stone']['count']}"
            self.stone_count.draw()
            self.wood_count.text = f"Wood: {self.resources['wood']['count']}"
            self.wood_count.draw()
            self.clay_count.text = f"Clay: {self.resources['clay']['count']}"
            self.clay_count.draw()
            self.papyrus_count.text = f"Papyrus: {self.resources['papyrus']['count']}"
            self.papyrus_count.draw()
            self.mana_count.text = f"Mana: {self.resources['mana']['count']}"
            self.mana_count.draw()
            
        if self.game_over:
            arcade.draw_rect_filled(
                arcade.XYWH(
                    self.width / 2,
                    self.height / 2,
                    self.width,
                    self.height
                ),
                (0, 0, 0, 150)
            )
            self.HAHA = arcade.Text(
                "YOU DIED",
                self.width / 2,
                self.height * 3 / 4,
                arcade.color.RED,
                48,
                anchor_x = "center",
                anchor_y = "center"
            )
            self.HAHA.draw()

class Player:

    def __init__(self, x, y):
        self.player_class = arcade.SpriteList()
        self.wizard = arcade.SpriteSolidColor(
            20,
            30,
            x,
            y,
            arcade.color.BLACK
        )
        self.player_class.append(self.wizard)
        
        self.upward_movement = False
        self.downward_movement = False
        self.rightward_movement = False
        self.leftward_movement = False

        self.health = 100
        self.damage_cooldown = 0
        self.damage_delay = 1.0

    def on_key_press(self, key, modifiers):

        if key == arcade.key.W:
            self.upward_movement = True
        if key == arcade.key.S:
            self.downward_movement = True
        if key == arcade.key.D:
            self.rightward_movement = True
        if key == arcade.key.A:
            self.leftward_movement = True
            
    def on_key_release(self, key, modifiers):

        if key == arcade.key.W:
            self.upward_movement = False
        if key == arcade.key.S:
            self.downward_movement = False
        if key == arcade.key.D:
            self.rightward_movement = False
        if key == arcade.key.A:
            self.leftward_movement = False

    def on_update(self, delta_time, enemy_spritelist, obstacle_spritelist):
        horizontal_movement = (
            int(self.rightward_movement) - int(self.leftward_movement)
        )
        vertical_movement = (
            int(self.upward_movement) - int(self.downward_movement)
        )
        movement_length = math.sqrt(
            horizontal_movement ** 2 + vertical_movement ** 2
        )
        old_x = self.player_class[0].center_x
        old_y = self.player_class[0].center_y
        if movement_length != 0:
            self.player_class[0].center_x += (
                horizontal_movement * 250 * delta_time / movement_length
            )
            for enemy in enemy_spritelist:
                if arcade.check_for_collision(
                    self.player_class[0],
                    enemy
                ):
                    self.player_class[0].center_x = old_x
                    break
            for obstacle in obstacle_spritelist:
                if arcade.check_for_collision(
                    obstacle,
                    self.player_class[0]
                ):
                    self.player_class[0].center_x = old_x
                    break
            self.player_class[0].center_y += (
                vertical_movement * 250 * delta_time / movement_length
            )
            for enemy in enemy_spritelist:
                if arcade.check_for_collision(
                    self.player_class[0],
                    enemy
                ):
                    self.player_class[0].center_y = old_y
                    break
            for obstacle in obstacle_spritelist:
                if arcade.check_for_collision(
                    obstacle,
                    self.player_class[0]
                ):
                    self.player_class[0].center_y = old_y
                    break

        self.damage_cooldown = max(
            0, self.damage_cooldown - delta_time
        )

class Enemy:
    def __init__(self, x, y, enemy_type, health, speed, priority, game_instance):
        
        self.enemy = arcade.SpriteSolidColor(
            30,
            30,
            x,
            y,
            arcade.color.RED
        )
        self.health = health
        self.priority = priority
        self.base_priority = priority
        self.game = game_instance
        self.type = enemy_type
        self.speed = speed
        self.is_dead = False

    @property
    def center_x(self):
        return self.enemy.center_x

    @property
    def center_y(self):
        return self.enemy.center_y
        
    def take_damage(self, damage):
        if self.is_dead: return
        self.health -= damage
        if self.health <= 0:
            self.get_styled_on()        

    def get_styled_on(self):
        self.enemy.remove_from_sprite_lists()
        self.game.enemy_objects.remove(self)
        self.game.targetables.remove(self)
        self.is_dead = True
        self.game.generate_resource(
            self.enemy.center_x,
            self.enemy.center_y,
            "mana"
        )

    def on_update(
        self,
        delta_time,
        player_x,
        player_y,
        player_sprite,
        enemy_spritelist,
        obstacle_spritelist,
        player
    ):
        if self.is_dead: return
        old_x = self.enemy.center_x
        old_y = self.enemy.center_y
        target_x = player_x - self.enemy.center_x
        target_y = player_y - self.enemy.center_y

        target = math.dist(
            (player_x, player_y),
            (self.enemy.center_x, self.enemy.center_y)
        )
            
        if target > 0:

            old_x = self.enemy.center_x

            self.enemy.center_x += (
                target_x * self.speed * delta_time / target
            )
            if arcade.check_for_collision(
                player_sprite,
                self.enemy
            ):
                self.enemy.center_x = old_x

                if player.damage_cooldown <= 0:
                    player.health -= 10
                    player.damage_cooldown = 1.0
                
            for enemy in enemy_spritelist:
                if  enemy is not self.enemy and arcade.check_for_collision(
                    enemy,
                    self.enemy
                ):
                    self.enemy.center_x = old_x
                    break

            for obstacle in obstacle_spritelist:
                if arcade.check_for_collision(
                    obstacle,
                    self.enemy
                ):
                    self.enemy.center_x = old_x
                    break
                
            old_y = self.enemy.center_y
                
            self.enemy.center_y += (
                target_y * self.speed * delta_time / target
            )
            
            if arcade.check_for_collision(
                player_sprite,
                self.enemy
            ):
                self.enemy.center_y = old_y

                if player.damage_cooldown <= 0:
                    player.health -= 10
                    player.damage_cooldown = 1.0
                
            for enemy in enemy_spritelist:
                if enemy is not self.enemy and arcade.check_for_collision(
                    enemy,
                    self.enemy
                ):
                    self.enemy.center_y = old_y
                    break

            for obstacle in obstacle_spritelist:
                if arcade.check_for_collision(
                    obstacle,
                    self.enemy
                ):
                    self.enemy.center_y = old_y
                    break

class Obstacle:
    def __init__(self, x, y, health, resource, priority, color, game_instance):
        self.obstacle = arcade.SpriteSolidColor(
            40,
            40,
            x,
            y,
            color
        )
        self.center_x = x
        self.center_y = y
        self.health = health
        self.resource = resource
        self.priority = priority
        self.base_priority = priority
        self.game = game_instance
        self.is_harvested = False

    def take_damage(self, damage):
        if self.is_harvested: return
        self.health -= damage
        if self.health <= 0:
            self.get_frickin_harvested()

    def get_frickin_harvested(self):
        self.obstacle.remove_from_sprite_lists()
        self.game.obstacle_objects.remove(self)
        self.game.targetables.remove(self)
        self.game.generate_resource(
            self.center_x,
            self.center_y,
            self.resource
        )
        self.is_harvested = True

class SpellProjectile(arcade.SpriteSolidColor):
    def __init__(self, player_x, player_y, damage, speed, size, max_range, target):
        super().__init__(size, size)
        self.color = arcade.color.CYAN
        self.center_x = player_x
        self.center_y = player_y
        self.damage = damage
        self.projectile_speed = speed
        self.range = max_range
        self.target = target

    def update(self, obstacles, enemies, delta_time):

        if isinstance(self.target, Enemy):
            target_x = self.target.enemy.center_x
            target_y = self.target.enemy.center_y
        else:
            target_x = self.target.obstacle.center_x
            target_y = self.target.obstacle.center_y
        
        travel_x = target_x - self.center_x
        travel_y = target_y - self.center_y
        
        travel = math.hypot(travel_x, travel_y)
        if travel > 0:
            
            x_direction = travel_x / travel
            y_direction = travel_y / travel
            
            self.center_x += x_direction * self.projectile_speed * delta_time
            self.center_y += y_direction * self.projectile_speed * delta_time

        if isinstance(self.target, Enemy):
            if arcade.check_for_collision(self, self.target.enemy):
                self.target.take_damage(self.damage)
                self.remove_from_sprite_lists()
                return
        else:
            if arcade.check_for_collision(self, self.target.obstacle):
                self.target.take_damage(self.damage)
                self.remove_from_sprite_lists()
                return

        for obstacle in obstacles:
            if arcade.check_for_collision(self, obstacle.obstacle):
                obstacle.take_damage(self.damage)
                self.remove_from_sprite_lists()
                return

        for enemy in enemies:
            if arcade.check_for_collision(self, enemy.enemy):
                enemy.take_damage(self.damage)
                self.remove_from_sprite_lists()
                return

game = Game()
arcade.run()
