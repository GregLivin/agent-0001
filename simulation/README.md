# CREW WORLD simulation

This simulation represents Agent-0001's real runtime state. It is not a decorative game.

## Locked design decisions
- Robotic humanoid avatar.
- Switchable first-person and third-person navigation.
- Dedicated Agent-0001 room.
- Runtime status and activity sourced from the Python API and WebSocket.
- Interactive workstation, research wall, knowledge library, memory terminal, and task terminal.

## Build order
1. Room shell, lighting, and furniture.
2. Robotic humanoid model and idle/work/read/communicate animations.
3. Third-person follow camera.
4. First-person camera and visible camera-mode switch.
5. Interactive room objects and terminal panels.
6. Runtime event synchronization.

Never animate the avatar as working unless the runtime reports a real active task. Show idle and offline states honestly.
