# Auto Collar for Autodesk Maya

**Auto Collar** is a free, lightweight rigging tool for Autodesk Maya designed to set up dynamic collars quickly and efficiently. 

Built on top of the **Maya Muscle** system, it remains 100% **game-engine friendly**. Because the final deformation is driven by a standard joint hierarchy, it can be baked and exported via **FBX** to Unreal Engine, Unity, or any other game engine. It also includes manual controllers so you can easily fine-tune the simulation.

## 🎥 Video Walkthrough
Watch the short demo on YouTube: https://youtu.be/vjveRxrrL3E

## ✨ Key Features
* **Game Engine Ready:** Joint-based output allows seamless FBX export after baking.
* **Maya Muscle Powered:** Automatic collision handling with customizable `Collider Settings`.
* **Hybrid Control:** Combine dynamic simulation with manual controller adjustments.
* **Fast Setup:** Automated curve, collision, and joint hierarchy generation.

## 🚀 Installation & Usage

1. Download `collarCollision_GUI_v07.py` from this repository.
2. Copy the file into your Maya scripts directory:
   ```text
   C:\Users\YOUR_USERNAME\Documents\maya\ver nr\scripts\collarCollision_GUI_v07.py
   ```
   *(Note: Replace `YOUR_USERNAME` with your Windows user name, or use your respective Maya version folder).*
3. Open **Autodesk Maya** and launch the **Script Editor**.
4. In a **Python** tab, paste and run the following code:
   ```python
  import importlib
  import collarCollision_GUI_v07
  importlib.reload(collarCollision_GUI_v07)
  collarCollision_GUI_v07.show_collar_collision_gui()
   ```
5. *(Optional)* Highlight the code in the Script Editor and drag it to your custom **Shelf** using the middle mouse button to create a quick-launch button.
