# AutoCollar

### Dynamic, game-engine-friendly collar rigging for Autodesk Maya

**Version:** 0.7  
**Availability:** Free to download  
**Technology:** Maya Muscle

## Overview

AutoCollar is a custom rigging utility for Autodesk Maya designed to simplify the creation of dynamic collar setups for character animation.

Built on the native Maya Muscle system, the tool combines collision-based dynamic behavior with traditional joint-based deformation and manual animation controls.

Unlike workflows that rely entirely on simulation, AutoCollar allows artists to retain direct control over the final deformation.

The resulting joint-based animation can be baked and exported through FBX, making the setup suitable for game engine workflows.

## Key Features

- Automated dynamic collar rigging setup
- Native Maya Muscle integration
- Automatic curve generation
- Automated joint hierarchy creation
- Collision-based interaction
- Customizable collider settings
- Automatic transfer of skin weights from the source mesh to the collider
- Manual animation controls
- Hybrid dynamic and keyframe animation workflow
- Joint-based final deformation
- Support for animation baking and FBX export
- Quick access through a custom Maya shelf button

## Video Demonstration

[![AutoCollar Video Demonstration](https://img.youtube.com/vi/vjveRxrrL3E/0.jpg)](https://youtu.be/vjveRxrrL3E)

[Watch the demonstration on YouTube](https://youtu.be/vjveRxrrL3E)

## Download

[Download collarCollision_GUI_v07.py](https://github.com/betonlufi/AutoCollar-Maya/raw/refs/heads/main/collarCollision_GUI_v07.py)

## Compatibility

- Autodesk Maya
- Python 3
- Maya Muscle (cMuscle)
- Windows installation workflow

The Maya Muscle plug-in must be available in your Maya installation.

Compatibility with individual Maya versions and other operating systems may vary.

## Installation

1. Download `collarCollision_GUI_v07.py` from this repository.
2. Copy the Python file into your Maya user scripts directory.

The default location on Windows is typically:

```text
Documents/maya/<version>/scripts/
```

Replace `<version>` with your installed Maya version.

3. Open Autodesk Maya.
4. Make sure the Maya Muscle plug-in is available and loaded.
5. Open the Script Editor and select the Python tab.
6. Run the following code:

```python
import importlib
import collarCollision_GUI_v07

importlib.reload(collarCollision_GUI_v07)
collarCollision_GUI_v07.show_collar_collision_gui()
```

## Creating a Shelf Button

For quick access to the tool:

1. Select the launcher code in the Python Script Editor.
2. Drag the selected code onto your custom Maya shelf using the middle mouse button.
3. Use the newly created shelf button to launch AutoCollar.

## Workflow

AutoCollar combines several rigging and animation techniques into a single workflow.

### Automated Rig Setup

Generate the required curves, collision setup, and joint hierarchy through the graphical user interface.

### Collider Skin Weight Transfer

Automatically collect the skin influences from the source mesh, apply them to the collider, and transfer the corresponding skin weights.

This reduces manual setup time and allows the collider to follow the deformation of the original character mesh.

### Dynamic Animation

Use Maya Muscle to generate collision-based collar movement and secondary motion.

### Manual Animation

Use the additional animation controls to refine the collar's position, silhouette, and movement.

### Hybrid Animation

Combine dynamic behavior with manual adjustments to achieve natural motion while maintaining artistic control.

For a complete setup and workflow demonstration, see the video tutorial above.

## Game Engine Workflow

The final deformation is driven by a standard joint hierarchy rather than a simulation-dependent mesh cache.

This makes it possible to:

- Bake the resulting joint animation in Maya.
- Export the animated skeleton and skinned mesh through FBX.
- Integrate the baked animation into game engines such as Unreal Engine or Unity.

The Maya Muscle simulation itself remains in Maya. Only the resulting baked joint animation needs to be exported.

## Use Cases

- Dynamic character collar rigging
- Clothing interaction with head and neck movement
- Secondary clothing deformation
- Game character rigging
- Cinematic character animation
- Hybrid dynamic and manually animated clothing setups

## Design Philosophy

Complex rigging systems should simplify the artist's workflow without sacrificing creative control or limiting pipeline compatibility.

AutoCollar combines native Maya technologies with automated rig construction to provide a practical solution for both traditional character animation and game-oriented workflows.

## Important

Always save a backup of your scene before modifying an existing character rig.

Test the tool in a disposable scene before integrating it into a production workflow.

Verify baked animation and FBX export results in your target game engine before production use.

## Author

**Zoltan Vass**  
Character TD | Technical Artist | Maya Tools Developer

- [GitHub Profile](https://github.com/betonlufi)
- [LinkedIn](https://www.linkedin.com/in/zoli-vass-aaa9913a/)
- [Professional Showreel](https://youtu.be/Hp-Coxo68zo)
