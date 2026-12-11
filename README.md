# Neon Rift Pong

A polished two-player or solo-vs-AI Pong game built with pygame.

## Unique feature: Rift Echo

Paddle hits charge a Rift meter. At 100%, activate it to summon two temporary
ghost paddles above and below the real paddle. Echoes block the ball and reflect
it back, creating a new defensive move instead of a standard power-up.

## Controls

| Action | Key |
| --- | --- |
| Left paddle | W / S |
| Right paddle | Up / Down |
| Activate left Rift Echo | E |
| Activate right Rift Echo | / or Right Shift |
| Start / restart | Enter |
| Pause / resume | Escape |
| Quit from pause menu | Q or QUIT button |
Press A for solo mode or D for two-player mode on the menu.
Each player begins with three lives. Losing the ball removes one life.
The match ends when a player has no lives remaining.

In solo mode, choose Easy, Medium, or Hard from the menu with the 1, 2, or 3
keys. You can also select a mode or difficulty by clicking it.
The window opens at roughly 90% of your desktop size and is resizable, with no
true fullscreen mode.

## Run

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe main.py
```