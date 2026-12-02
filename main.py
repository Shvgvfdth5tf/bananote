import os
import flet as ft
from engine import Engine

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


def main(page: ft.Page):
    Engine(page)


if __name__ == "__main__":
    ft.run(main, assets_dir=ASSETS)
