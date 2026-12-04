"""Juego de salto: mueve un cuadrado y evita los obstáculos."""

import random

from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Ellipse, InstructionGroup, Rectangle
from kivy.metrics import dp
from kivy.properties import NumericProperty, StringProperty
from kivy.utils import get_color_from_hex

from hub.panel import PanelScreen


class PilarPanel(PanelScreen):
    run_update = True

    score = NumericProperty(0)
    best = NumericProperty(0)
    level = NumericProperty(1)
    phase = StringProperty("ready")

    def on_build(self):
        self.best = self.load("best", 0)
        self.stage = self.ids.stage
        self.player_texture = CoreImage(self.asset("personaje.jpg")).texture
        self.player_aspect = self.player_texture.width / self.player_texture.height
        self._build_scene()
        self.stage.bind(size=lambda *_args: self._layout())
        self._layout()
        self.new_game()

    def _build_scene(self):
        with self.stage.canvas:
            self.sky_color = Color(*get_color_from_hex("#87CEEB"))
            self.sky = Rectangle(pos=(0, 0), size=(10, 10))
            Color(*get_color_from_hex("#FFD84D"))
            self.sun = Ellipse(pos=(0, 0), size=(10, 10))
            self.ground_color = Color(*get_color_from_hex("#62C968"))
            self.ground = Rectangle(pos=(0, 0), size=(10, 10))
            Color(1, 1, 1, 1)
            self.player = Rectangle(
                pos=(0, 0),
                size=(10, 10),
                texture=self.player_texture,
            )
            self.obstacle_masks = []
            self.obstacle_art = []
            for _ in range(3):
                Color(1, 1, 1, 0)
                mask = Rectangle(pos=(-100, -100), size=(10, 10))
                self.obstacle_masks.append(mask)

                safe_group = InstructionGroup()
                safe_outline_color = Color(0.45, 0.25, 0.04, 0)
                safe_group.add(safe_outline_color)
                safe_outline = Rectangle()
                safe_group.add(safe_outline)
                safe_fill_color = Color(0.93, 0.66, 0.1, 0)
                safe_group.add(safe_fill_color)
                safe_fill = Rectangle()
                safe_group.add(safe_fill)
                safe_detail_color = Color(0.5, 0.29, 0.05, 0)
                safe_group.add(safe_detail_color)
                safe_details = [Rectangle() for _ in range(3)]
                for detail in safe_details:
                    safe_group.add(detail)
                self.stage.canvas.add(safe_group)

                danger_group = InstructionGroup()
                danger_color = Color(0.22, 0.58, 0.21, 0)
                danger_group.add(danger_color)
                danger_shapes = [Rectangle() for _ in range(5)]
                for shape in danger_shapes:
                    danger_group.add(shape)
                self.stage.canvas.add(danger_group)

                self.obstacle_art.append({
                    "safe_colors": (
                        safe_outline_color,
                        safe_fill_color,
                        safe_detail_color,
                    ),
                    "safe_shapes": (safe_outline, safe_fill, *safe_details),
                    "danger_color": danger_color,
                    "danger_shapes": danger_shapes,
                })
        self._obstacle_kinds = ["safe"] * len(self.obstacle_masks)

    def _layout(self):
        width, height = self.stage.size
        ground_height = dp(70)
        self.ground.pos = (0, 0)
        self.ground.size = (width, ground_height)
        self.sky.pos = (0, ground_height)
        self.sky.size = (width, height - ground_height)
        sun_size = dp(54)
        self.sun.pos = (width - sun_size - dp(24), height - sun_size - dp(24))
        self.sun.size = (sun_size, sun_size)
        self.ground_y = ground_height
        player_height = dp(64)
        self.player_size = (player_height * self.player_aspect, player_height)
        if self.phase == "ready":
            self.player.pos = (dp(48), self.ground_y)
            self.player.size = self.player_size

    def new_game(self):
        self.score = 0
        self.level = 1
        self.phase = "ready"
        self.player_speed = 0
        width = self.stage.width
        self.sky_color.rgba = get_color_from_hex("#87CEEB")
        self.ground_color.rgba = get_color_from_hex("#62C968")
        self.player.pos = (dp(48), self.ground_y)
        self.player.size = self.player_size
        for index, obstacle in enumerate(self.obstacle_masks):
            self._set_obstacle_kind(index, "safe" if index != 1 else "danger")
            obstacle.pos = (width + dp(260) * (index + 1), self.ground_y)
            self._layout_obstacle(index)

    def hits_player(self, obstacle):
        player_x = self.player.pos[0] + dp(4)
        player_y = self.player.pos[1] + dp(3)
        player_width = self.player.size[0] - dp(8)
        player_height = self.player.size[1] - dp(6)
        obstacle_x, obstacle_y = obstacle.pos
        obstacle_width, obstacle_height = obstacle.size
        return (
            player_x < obstacle_x + obstacle_width
            and player_x + player_width > obstacle_x
            and player_y < obstacle_y + obstacle_height
            and player_y + player_height > obstacle_y
        )

    def start_game(self):
        self.score = 0
        self.level = 1
        self.phase = "play"
        self.jump()

    def _set_obstacle_kind(self, index, kind):
        self._obstacle_kinds[index] = kind
        mask = self.obstacle_masks[index]
        art = self.obstacle_art[index]
        if kind == "danger":
            mask.size = (dp(32), dp(48))
            safe_alpha, danger_alpha = 0, 1
        else:
            mask.size = (dp(54), dp(34))
            safe_alpha, danger_alpha = 1, 0
        for color, rgb in zip(
            art["safe_colors"],
            ((0.45, 0.25, 0.04), (0.93, 0.66, 0.1), (0.5, 0.29, 0.05)),
        ):
            color.rgba = (*rgb, safe_alpha)
        art["danger_color"].rgba = (0.22, 0.58, 0.21, danger_alpha)
        self._layout_obstacle(index)

    def _layout_obstacle(self, index):
        x, y = self.obstacle_masks[index].pos
        width, height = self.obstacle_masks[index].size
        art = self.obstacle_art[index]

        outline, fill, top_line, middle_line, side_line = art["safe_shapes"]
        outline.pos = (x, y)
        outline.size = (width, height)
        fill.pos = (x + dp(2), y + dp(2))
        fill.size = (width - dp(4), height - dp(4))
        top_line.pos = (x + dp(3), y + height * 0.32)
        top_line.size = (width - dp(6), dp(2))
        middle_line.pos = (x + dp(3), y + height * 0.62)
        middle_line.size = (width - dp(6), dp(2))
        side_line.pos = (x + width * 0.48, y + dp(3))
        side_line.size = (dp(2), height - dp(6))

        trunk, left_arm, left_joint, right_arm, right_joint = art["danger_shapes"]
        trunk.pos = (x + width * 0.34, y)
        trunk.size = (width * 0.32, height)
        left_arm.pos = (x, y + height * 0.43)
        left_arm.size = (width * 0.32, height * 0.16)
        left_joint.pos = (x + width * 0.16, y + height * 0.43)
        left_joint.size = (width * 0.16, height * 0.38)
        right_arm.pos = (x + width * 0.5, y + height * 0.58)
        right_arm.size = (width * 0.34, height * 0.16)
        right_joint.pos = (x + width * 0.68, y + height * 0.58)
        right_joint.size = (width * 0.16, height * 0.32)

    def _recycle_obstacle(self, index):
        obstacle = self.obstacle_masks[index]
        obstacle_x = max(
            other.pos[0] + other.size[0] for other in self.obstacle_masks
        ) + dp(260)
        obstacle_x += random.uniform(dp(20), dp(100))
        kind = "danger" if random.random() < 0.35 else "safe"
        self._set_obstacle_kind(index, kind)
        obstacle.pos = (obstacle_x, self.ground_y)
        self._layout_obstacle(index)

    def jump(self):
        if self.phase == "ready":
            self.start_game()
            return
        if self.phase == "play" and self.player.pos[1] <= self.ground_y + 1:
            self.player_speed = dp(620)

    def update(self, dt):
        if self.phase != "play":
            return

        self.score += dt
        self.level = int(self.score // 10) + 1

        gravity = dp(1450)
        speed = dp(190) + (self.level - 1) * dp(18)

        self.player_speed -= gravity * dt
        player_x, player_y = self.player.pos
        player_y += self.player_speed * dt
        if player_y < self.ground_y:
            player_y = self.ground_y
            self.player_speed = 0
        self.player.pos = (player_x, player_y)

        for index, obstacle in enumerate(self.obstacle_masks):
            obstacle_x, obstacle_y = obstacle.pos
            obstacle_x -= speed * dt
            if obstacle_x + obstacle.size[0] < 0:
                self._recycle_obstacle(index)
                continue
            obstacle.pos = (obstacle_x, obstacle_y)
            self._layout_obstacle(index)

            if self.hits_player(obstacle):
                if self._obstacle_kinds[index] == "danger":
                    self.game_over()
                    return
                obstacle_x = max(
                    obstacle_x,
                    self.player.pos[0] + self.player.size[0] + dp(2),
                )
                obstacle.pos = (obstacle_x, obstacle_y)
                self._layout_obstacle(index)

    def game_over(self):
        if self.phase != "play":
            return
        self.phase = "over"
        self._save_best()

    def _save_best(self):
        seconds = int(self.score)
        if seconds > self.best:
            self.best = seconds
            self.save("best", self.best)
            self.toast("¡Nuevo récord!")

    def play_again(self):
        self.new_game()
        self.phase = "ready"

    def on_touch_down(self, touch):
        if super().on_touch_down(touch):
            return True
        if self.phase == "ready" or self.phase == "play":
            self.jump()
            return True
        return False
