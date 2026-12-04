"""Juego de ordenar bolas por color en tubos."""

import random

from kivy.graphics import Color, Ellipse, Line
from kivy.metrics import dp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.widget import Widget

from hub.panel import PanelScreen


COLORES = [
    (0.95, 0.25, 0.30, 1),
    (0.20, 0.58, 0.95, 1),
    (0.98, 0.78, 0.20, 1),
    (0.22, 0.78, 0.48, 1),
    (0.67, 0.38, 0.91, 1),
    (0.10, 0.78, 0.84, 1),
]
TUBOS_ORDENADOS = len(COLORES)
TUBOS_VACIOS = 2
CAPACIDAD_TUBO = 4


class JorgeTube(Widget):
    """Dibuja un tubo y sus bolas."""

    colors = ListProperty([])
    selected = BooleanProperty(False)

    def __init__(self, index, select_callback, **kwargs):
        super().__init__(**kwargs)
        self.index = index
        self.select_callback = select_callback
        self.bind(pos=self._draw, size=self._draw, colors=self._draw, selected=self._draw)
        self._draw()

    def _draw(self, *_):
        self.canvas.clear()
        with self.canvas:
            tube_width = min(self.width * 0.7, dp(72))
            tube_height = min(self.height * 0.8, dp(136))
            left = self.center_x - tube_width / 2
            bottom = self.y + dp(8)
            top = bottom + tube_height
            line_color = (1, 0.82, 0.35, 1) if self.selected else (0.75, 0.82, 0.95, 1)

            Color(*line_color)
            Line(
                points=[
                    left, top,
                    left, bottom + dp(12),
                    left + dp(10), bottom,
                    left + tube_width - dp(10), bottom,
                    left + tube_width, bottom + dp(12),
                    left + tube_width, top,
                ],
                width=dp(2),
                joint="round",
            )

            ball_size = min(tube_width * 0.72, dp(26))
            ball_step = ball_size + dp(2)
            ball_left = self.center_x - ball_size / 2
            for position, color_index in enumerate(self.colors):
                Color(*COLORES[color_index])
                Ellipse(
                    pos=(ball_left, bottom + dp(6) + position * ball_step),
                    size=(ball_size, ball_size),
                )

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            self.select_callback(self.index)
            return True
        return super().on_touch_down(touch)


class JorgePanel(PanelScreen):
    moves = NumericProperty(0)
    message = StringProperty("Toca un tubo con bolas y luego el tubo de destino.")
    run_update = False

    def on_build(self):
        self._tube_widgets = []
        self._history = []
        self._selected_tube = None
        self.restart()

    def restart(self):
        balls = []
        for color_index in range(len(COLORES)):
            balls.extend([color_index] * CAPACIDAD_TUBO)
        random.shuffle(balls)

        self.tubes = [
            balls[index * CAPACIDAD_TUBO:(index + 1) * CAPACIDAD_TUBO]
            for index in range(TUBOS_ORDENADOS)
        ]
        self.tubes.extend([[] for _ in range(TUBOS_VACIOS)])
        self.moves = 0
        self._history = []
        self._selected_tube = None
        self.message = "Elige un tubo para empezar."

        grid = self.ids.tubes_grid
        grid.clear_widgets()
        self._tube_widgets = []
        for index, balls_in_tube in enumerate(self.tubes):
            tube_widget = JorgeTube(index, self.select_tube)
            tube_widget.colors = list(balls_in_tube)
            self._tube_widgets.append(tube_widget)
            grid.add_widget(tube_widget)

    def select_tube(self, tube_index):
        if self._selected_tube is None:
            if self.tubes[tube_index]:
                self._selected_tube = tube_index
                self.message = "Ahora toca el tubo donde quieres poner la bola."
            else:
                self.message = "Ese tubo está vacío. Elige uno con bolas."
            self._refresh_tubes()
            return

        source_index = self._selected_tube
        if tube_index == source_index:
            self._selected_tube = None
            self.message = "Selección cancelada."
            self._refresh_tubes()
            return

        source = self.tubes[source_index]
        destination = self.tubes[tube_index]
        can_move = (
            len(destination) < CAPACIDAD_TUBO
            and (not destination or destination[-1] == source[-1])
        )

        if can_move:
            self._history.append([list(tube) for tube in self.tubes])
            destination.append(source.pop())
            self.moves += 1
            self._selected_tube = None
            if self._is_solved():
                self.message = "Muy bien, dejaste todos los colores bien puestos."
            else:
                self.message = "Movimiento hecho. Sigue ordenando los colores."
        elif destination:
            self._selected_tube = tube_index
            self.message = "Tubo seleccionado. Elige un destino válido."
        else:
            self._selected_tube = None
            self.message = "No se puede mover ahí. Elige otro tubo."

        self._refresh_tubes()

    def undo(self):
        if not self._history:
            self.message = "Todavía no hay movimientos para deshacer."
            return
        self.tubes = self._history.pop()
        self.moves -= 1
        self._selected_tube = None
        self.message = "Se deshizo el último movimiento."
        self._refresh_tubes()

    def _is_solved(self):
        return all(
            not tube
            or (
                len(tube) == CAPACIDAD_TUBO
                and all(color == tube[0] for color in tube)
            )
            for tube in self.tubes
        )

    def _refresh_tubes(self):
        for index, tube_widget in enumerate(self._tube_widgets):
            tube_widget.colors = list(self.tubes[index])
            tube_widget.selected = index == self._selected_tube
