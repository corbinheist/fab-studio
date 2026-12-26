.PHONY: sync smoke test lint typecheck check publish-github setup-mac setup-linux setup-addons

sync:
	uv sync

smoke:
	uv run fab-studio smoke

test:
	uv run pytest

lint:
	uv run ruff check .

typecheck:
	pyright

check: lint typecheck test smoke

publish-github:
	bash scripts/publish-github.sh

setup-mac:
	brew install --cask freecad blender inkscape seamly2d

setup-linux:
	sudo pacman -S --needed uv freecad blender inkscape

setup-addons:
	bash scripts/install-addons.sh
