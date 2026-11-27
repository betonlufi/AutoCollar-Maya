# -*- coding: utf-8 -*-
"""Collar Collision Tool - modular functions (Maya Python).

Run/import this file without changing the scene. Call functions in order:
  create_collar_curve()             # select vertices in order, front -> right -> back -> left
  create_collar_clusters()          # select the new curve
  create_collar_offset_groups()
  position_collar_offset_groups()
  build_collar_keepouts()          # requires Maya Muscle
  connect_collar_collider()        # requires Muscle collider named 'collider'
  set_collar_keepout_directions()  # preset axis directions
  build_collar_joints()
  build_collar_manual_ctrls()

IMPORTANT: The MEL collider connection is not yet guarded against repeat connections.
Run connect_collar_collider() only once per fresh KeepOut setup.
"""

# Create curve

import maya.cmds as cmds
import re
import maya.mel as mel

def create_collar_curve():
    # Track Selection Order must be enabled before selecting vertices.
    if not cmds.selectPref(q=True, trackSelectionOrder=True):
        cmds.warning(
            "Enable Track Selection Order, then reselect vertices in order."
        )
        cmds.selectPref(trackSelectionOrder=True)
        return

    vertices = cmds.ls(orderedSelection=True, flatten=True) or []
    vertices = [v for v in vertices if ".vtx[" in v]

    if len(vertices) < 2:
        cmds.warning("Select at least 2 vertices in order.")
        return

    positions = [
        cmds.pointPosition(v, world=True)
        for v in vertices
    ]

    # Degree 1 requires at least 2 points.
    degree = 1

    if cmds.objExists("Collar_Collision_crv"):
        cmds.warning("Collar: Curve already exists. Skipping.")
        return

    curve = cmds.curve(
        name="Collar_Collision_crv",
        degree=degree,
        point=positions
    )

    cmds.select(curve, replace=True)

    print("Created:", curve)
    print("Points:", len(positions))
    print("Degree:", degree)







# Create clusters





def create_collar_clusters():

    selection = cmds.ls(selection=True, long=True)

    if not selection:
        cmds.warning("Select the Collar Collision curve!")
        return

    curve = selection[0]

    shapes = cmds.listRelatives(
        curve, shapes=True, noIntermediate=True,
        fullPath=True, type="nurbsCurve"
    ) or []

    if not shapes:
        cmds.warning("Selected object is not a NURBS curve!")
        return

    cv_count = cmds.getAttr(shapes[0] + ".controlPoints", size=True)

    print("Curve:", curve)
    print("CV Count:", cv_count)

    if cmds.objExists("Collar_Clusters_grp") or cmds.ls("Collar_*_clsHandle"):
        cmds.warning("Collar: Clusters or cluster group already exist. Skipping.")
        return

    handles = []

    for i in range(cv_count):

        cv = "{}.cv[{}]".format(curve, i)

        position = cmds.pointPosition(cv, world=True)

        cluster_node, cluster_handle = cmds.cluster(
            cv,
            name="Collar_{:02d}_cls".format(i + 1),
            relative=False
        )

        handles.append(cluster_handle)

        print("Created:", cluster_handle)

    cmds.select(handles, replace=True)

    print("Collar clusters created successfully!")



# Create Cluster Offset Group




def create_collar_offset_groups():

    # Find existing cluster handles
    handles = cmds.ls("Collar_*_clsHandle", type="transform") or []
    handles = sorted(handles)

    if not handles:
        cmds.warning("No Collar cluster handles found!")
        return

    # Prevent accidentally building duplicate groups
    if cmds.objExists("Collar_Clusters_grp"):
        cmds.warning("Collar_Clusters_grp already exists!")
        return

    # Create main group at world origin
    main_grp = cmds.group(
        empty=True,
        name="Collar_Clusters_grp",
        world=True
    )

    for handle in handles:

        # Save the handle's world matrix
        world_matrix = cmds.xform(
            handle,
            query=True,
            worldSpace=True,
            matrix=True
        )

        # Create offset group at world origin
        offset_grp = cmds.group(
            empty=True,
            name=handle.replace("_clsHandle", "_Offset_grp"),
            world=True
        )

        # Match the group to the cluster handle
        cmds.xform(
            offset_grp,
            worldSpace=True,
            matrix=world_matrix
        )

        # Parent handle while preserving world transform
        cmds.parent(handle, offset_grp, absolute=True)

        # Parent offset group under main group
        cmds.parent(offset_grp, main_grp, absolute=True)

        print("Created:", offset_grp, "->", handle)

    cmds.select(clear=True)

    print("Collar Offset Groups created successfully!")



# Offset group move into position





def position_collar_offset_groups():

    curve = "Collar_Collision_crv"

    if not cmds.objExists(curve):
        cmds.warning("Collar curve not found!")
        return

    groups = cmds.ls("Collar_*_Offset_grp", type="transform") or []
    groups = sorted(groups)

    if not groups:
        cmds.warning("No Collar Offset groups found!")
        return

    for grp in groups:

        match = re.search(r"Collar_(\d+)_Offset_grp", grp)

        if not match:
            continue

        index = int(match.group(1)) - 1

        cv = "{}.cv[{}]".format(curve, index)

        position = cmds.pointPosition(cv, world=True)

        handle = "Collar_{:02d}_clsHandle".format(index + 1)

        if not cmds.objExists(handle):
            cmds.warning("Missing handle: " + handle)
            continue

        # Preserve handle's world matrix
        original_matrix = cmds.xform(
            handle, query=True, worldSpace=True, matrix=True
        )

        # Move offset group to CV position
        cmds.xform(
            grp, worldSpace=True, translation=position
        )

        # Restore handle's world matrix
        cmds.xform(
            handle, worldSpace=True, matrix=original_matrix
        )

        print("Positioned:", grp)

    print("All Collar Offset Groups positioned!")



# Create Ofsset hierarchy groups





def build_collar_keepouts():

    main_grp = "Collar_Clusters_grp"

    if not cmds.objExists(main_grp):
        cmds.warning("Collar_Clusters_grp not found!")
        return

    groups = cmds.listRelatives(
        main_grp,
        children=True,
        type="transform",
        fullPath=True
    ) or []

    groups = sorted(
        g for g in groups
        if g.split("|")[-1].endswith("_Offset_grp")
    )

    if not groups:
        cmds.warning("No Collar Offset groups found!")
        return

    to_build = []

    for grp in groups:

        descendants = cmds.listRelatives(
            grp,
            allDescendents=True,
            type="transform",
            fullPath=True
        ) or []

        has_keepout = any(
            cmds.listRelatives(
                node,
                shapes=True,
                type="cMuscleKeepOut"
            )
            for node in descendants
        )

        if has_keepout:
            print("Skipping existing KeepOut:", grp)
        else:
            to_build.append(grp)

    if not to_build:
        print("All Collar KeepOut systems already exist.")
        return

    cmds.select(to_build, replace=True)

    print("Building KeepOuts for:", len(to_build))

    mel.eval("cMuscle_rigKeepOutSel();")

    print("Collar KeepOut creation finished!")



# Collar – Connect Collider to KeepOut

COLLAR_ACTIVE_COLLIDER = None   

def connect_collar_collider(collider="collider"):
    
    global COLLAR_ACTIVE_COLLIDER
    
    main_grp = "Collar_Clusters_grp"

    if not cmds.objExists(main_grp):
        cmds.warning("Collar: Cluster group not found.")
        return

    if not cmds.objExists(collider):
        cmds.warning("Collar: Collider not found.")
        return

    groups = cmds.listRelatives(
        main_grp,
        children=True,
        type="transform",
        fullPath=True
    ) or []

    groups = sorted(
        grp for grp in groups
        if grp.split("|")[-1].startswith("Collar_")
        and grp.split("|")[-1].endswith("_Offset_grp")
    )

    valid_groups = []

    for grp in groups:

        descendants = cmds.listRelatives(
            grp,
            allDescendents=True,
            type="transform",
            fullPath=True
        ) or []

        has_keepout = any(
            cmds.listRelatives(
                node,
                shapes=True,
                type="cMuscleKeepOut"
            )
            for node in descendants
        )

        if has_keepout:
            valid_groups.append(grp)
        else:
            cmds.warning(
                "Collar: No KeepOut under {}".format(grp)
            )

    if not valid_groups:
        cmds.warning("Collar: No KeepOut groups to connect.")
        return

    # Selection order from working AutoSkirt tool
    cmds.select(valid_groups, replace=True)
    cmds.select(collider, add=True)

    print(
        "Collar: Connecting collider to {} KeepOut groups...".format(
            len(valid_groups)
        )
    )

    mel.eval(
        "cMuscle_keepOutAddRemMuscle(1);"
    )

    print("Collar: Connection command completed.")

    
    COLLAR_ACTIVE_COLLIDER = cmds.ls(collider, long=True)[0]

    # Store collider reference in the Maya scene
    if not cmds.attributeQuery(
        "collarCollider",
        node=main_grp,
        exists=True
    ):
        cmds.addAttr(
            main_grp,
            longName="collarCollider",
            attributeType="message"
        )

    cmds.connectAttr(
        COLLAR_ACTIVE_COLLIDER + ".message",
        main_grp + ".collarCollider",
        force=True
    )

    print("Collar: Collider reference saved.")


# Collar – Automatic KeepOut Directions




def set_collar_keepout_directions():

    # Vertex selection convention: 01 front center, then character right,
    # opposite midpoint back center, then character left.
    # Preset assumes the middle index corresponds to the back center.
    curve = "Collar_Collision_crv"
    if not cmds.objExists(curve):
        cmds.warning("Collar: Collision curve not found.")
        return
    shape = cmds.listRelatives(curve, shapes=True, noIntermediate=True,
                               type="nurbsCurve") or []
    if not shape:
        cmds.warning("Collar: Curve shape not found.")
        return
    count = cmds.getAttr(shape[0] + ".controlPoints", size=True)
    if count < 4:
        cmds.warning("Collar: Direction preset requires at least 4 CVs.")
        return

    back = count // 2 + 1
    directions = {1: (0, 0, 1), back: (0, 0, -1)}
    for i in range(2, back):
        directions[i] = (-1, 0, 0)
    for i in range(back + 1, count + 1):
        directions[i] = (1, 0, 0)

    for index, direction in sorted(directions.items()):

        group = "Collar_{:02d}_Offset_grp".format(index)

        if not cmds.objExists(group):
            cmds.warning("Missing group: {}".format(group))
            continue

        shapes = cmds.listRelatives(
            group,
            allDescendents=True,
            type="cMuscleKeepOut",
            fullPath=True
        ) or []

        if not shapes:
            cmds.warning("No KeepOut found: {}".format(group))
            continue

        for shape in shapes:

            cmds.setAttr(
                shape + ".inDirectionX",
                direction[0]
            )

            cmds.setAttr(
                shape + ".inDirectionY",
                direction[1]
            )

            cmds.setAttr(
                shape + ".inDirectionZ",
                direction[2]
            )

        print(
            "{} -> {}".format(group, direction)
        )

    print("Collar: KeepOut directions updated!")



# Collar Joint Builder



def build_collar_joints():

    curve = "Collar_Collision_crv"
    root = "Collar_Joints_grp"

    if not cmds.objExists(curve):
        cmds.warning("Collar: Curve not found!")
        return

    shapes = cmds.listRelatives(
        curve,
        shapes=True,
        noIntermediate=True,
        fullPath=True,
        type="nurbsCurve"
    ) or []

    if not shapes:
        cmds.warning("Collar: Curve shape not found!")
        return

    shape = shapes[0]

    cv_count = cmds.getAttr(
        shape + ".controlPoints",
        size=True
    )

    if not cmds.objExists(root):
        root = cmds.group(
            empty=True,
            name=root
        )

    # Keep the group in world space at identity.
    # Do not move or rotate this group later.

    for i in range(cv_count):

        number = i + 1

        joint_name = "Collar_{:02d}_jnt".format(number)
        poci_name = "Collar_{:02d}_POCI".format(number)

        if cmds.objExists(joint_name):
            joint = joint_name
            print("Existing joint:", joint)
        else:
            position = cmds.pointPosition(
                "{}.cv[{}]".format(curve, i),
                world=True
            )

            cmds.select(clear=True)

            joint = cmds.joint(
                name=joint_name,
                position=position,
                radius=0.5
            )

        if cmds.objExists(poci_name):
            poci = poci_name
        else:
            poci = cmds.createNode(
                "pointOnCurveInfo",
                name=poci_name
            )

        if not cmds.isConnected(
            shape + ".worldSpace[0]",
            poci + ".inputCurve"
        ):
            cmds.connectAttr(
                shape + ".worldSpace[0]",
                poci + ".inputCurve",
                force=True
            )

        cmds.setAttr(
            poci + ".parameter",
            i
        )

        existing_driver = cmds.connectionInfo(
            joint + ".translate", sourceFromDestination=True
        )
        if not existing_driver:
            cmds.connectAttr(poci + ".position", joint + ".translate")
        elif existing_driver == poci + ".position":
            pass
        elif existing_driver.endswith("_ManualOffset_PMA.output3D"):
            print("Preserving manual CTRL driver:", joint)
        else:
            cmds.warning("Collar: Unexpected joint driver on {}: {}".format(
                joint, existing_driver))
            continue

        # Parent joint under root, preserving
        # the translate connection.
        parent = cmds.listRelatives(
            joint,
            parent=True,
            fullPath=False
        ) or []

        if not parent or parent[0] != root:
            cmds.parent(
                joint,
                root,
                relative=True
            )

        print(
            "{} -> CV[{}]".format(
                joint_name,
                i
            )
        )

    print(
        "Collar: {} joints ready!".format(cv_count)
    )



# Build CTRLs





def build_collar_manual_ctrls():

    root = "Collar_Joints_grp"

    if not cmds.objExists(root):
        cmds.warning("Collar: Joints group not found.")
        return

    created = 0

    curve_shape = cmds.listRelatives("Collar_Collision_crv", shapes=True, noIntermediate=True, type="nurbsCurve") or []
    if not curve_shape:
        cmds.warning("Collar: Collision curve not found.")
        return
    cv_count = cmds.getAttr(curve_shape[0] + ".controlPoints", size=True)

    for i in range(1, cv_count + 1):

        prefix = "Collar_{:02d}".format(i)

        joint = prefix + "_jnt"
        poci = prefix + "_POCI"

        ctrl_name = prefix + "_Ctrl"
        grp_name = prefix + "_Ctrl_grp"
        pma_name = prefix + "_ManualOffset_PMA"

        # -----------------------------------------
        # Validate existing nodes
        # -----------------------------------------

        if not cmds.objExists(joint):
            cmds.warning("Missing joint: " + joint)
            continue

        if not cmds.objExists(poci):
            cmds.warning("Missing POCI: " + poci)
            continue

        if any(
            cmds.objExists(name)
            for name in (ctrl_name, grp_name, pma_name)
        ):
            cmds.warning(
                "{}: CTRL setup already exists. Skipping.".format(
                    prefix
                )
            )
            continue

        source = cmds.connectionInfo(
            joint + ".translate",
            sourceFromDestination=True
        )

        if source != poci + ".position":
            cmds.warning(
                "{}: Unexpected joint driver: {}".format(
                    prefix, source
                )
            )
            continue

        # -----------------------------------------
        # Read current joint world position
        # -----------------------------------------

        position = cmds.xform(
            joint,
            query=True,
            worldSpace=True,
            translation=True
        )

        # -----------------------------------------
        # Create manual CTRL
        # -----------------------------------------

        # Spherical wireframe controller: three orthogonal NURBS circles.
        # All curve shapes live under one transform, so the original
        # additive-translation rig and controller name remain unchanged.
        ctrl = cmds.circle(
            name=ctrl_name, normal=(1, 0, 0),
            radius=1.5, constructionHistory=False
        )[0]
        for normal in ((0, 1, 0), (0, 0, 1)):
            temp = cmds.circle(
                normal=normal, radius=1.5, constructionHistory=False
            )[0]
            for shape in cmds.listRelatives(temp, shapes=True, fullPath=True) or []:
                cmds.parent(shape, ctrl, shape=True, relative=True)
            cmds.delete(temp)

        grp = cmds.group(
            ctrl,
            name=grp_name
        )

        cmds.xform(
            grp,
            worldSpace=True,
            translation=position
        )

        # -----------------------------------------
        # Create additive position node
        # -----------------------------------------

        pma = cmds.createNode(
            "plusMinusAverage",
            name=pma_name
        )

        cmds.setAttr(
            pma + ".operation",
            1
        )

        cmds.connectAttr(
            poci + ".position",
            pma + ".input3D[0]"
        )

        cmds.connectAttr(
            ctrl + ".translate",
            pma + ".input3D[1]"
        )

        # -----------------------------------------
        # Replace direct joint connection
        # -----------------------------------------

        cmds.disconnectAttr(
            poci + ".position",
            joint + ".translate"
        )

        cmds.connectAttr(
            pma + ".output3D",
            joint + ".translate"
        )

        # -----------------------------------------
        # CTRL follows collision
        # -----------------------------------------

        cmds.connectAttr(
            poci + ".position",
            grp + ".translate"
        )

        # -----------------------------------------
        # Lock unused CTRL channels
        # -----------------------------------------

        for attr in (
            "rotateX",
            "rotateY",
            "rotateZ",
            "scaleX",
            "scaleY",
            "scaleZ"
        ):
            cmds.setAttr(
                ctrl + "." + attr,
                lock=True,
                keyable=False,
                channelBox=False
            )

        created += 1

        print("{}: Manual CTRL created.".format(prefix))

    print(
        "Collar: {} new manual controllers created.".format(
            created
        )
    )




# -----------------------------------------------------------------------------
# Maya GUI - v0.7 (the rig builder functions above remain modular)
# -----------------------------------------------------------------------------

import traceback

COLLAR_GUI_WINDOW = "collarCollisionToolWindow"
COLLAR_GUI_COLLIDER_FIELD = "collarCollisionColliderField"
COLLAR_GUI_SOURCE_FIELD = "collarCollisionSourceField"


def collar_gui_run(func, *args):
    """Run a build step and report errors without hiding Maya diagnostics."""
    try:
        return func(*args)
    except Exception as exc:
        cmds.warning("Collar Tool: {} failed: {}".format(func.__name__, exc))
        traceback.print_exc()


def collar_gui_set_collider(*_):
    selection = cmds.ls(selection=True, long=True, objectsOnly=True) or []
    if len(selection) != 1:
        cmds.warning("Collar: Select exactly one collider mesh transform.")
        return
    node = selection[0]
    if cmds.nodeType(node) == "mesh":
        parents = cmds.listRelatives(node, parent=True, fullPath=True) or []
        node = parents[0] if parents else node
    shapes = cmds.listRelatives(node, shapes=True, noIntermediate=True, type="mesh") or []
    if not shapes:
        cmds.warning("Collar: Selected object is not a polygon mesh.")
        return
    cmds.textFieldButtonGrp(COLLAR_GUI_COLLIDER_FIELD, edit=True, text=node)
    print("Collar: Collider selected:", node)


def collar_gui_get_collider():
    collider = cmds.textFieldButtonGrp(COLLAR_GUI_COLLIDER_FIELD, query=True, text=True).strip()
    if not collider or not cmds.objExists(collider):
        cmds.warning("Collar: Select a valid collider first.")
        return None
    return collider


def collar_gui_muscle_shapes(collider):
    # Muscle conversion may add a separate transform/shape in Maya.
    descendants = [collider] + (cmds.listRelatives(collider, allDescendents=True, fullPath=True) or [])
    return [n for n in descendants if cmds.nodeType(n) == "cMuscleObject"]


def collar_gui_convert_muscle(*_):
    collider = collar_gui_get_collider()
    if not collider:
        return
    if collar_gui_muscle_shapes(collider):
        cmds.warning("Collar: Collider already has a Muscle Object. Skipping.")
        return
    cmds.select(collider, replace=True)
    # Maya Muscle's Convert Surface to Muscle MEL command; verify in Maya 2023.
    try:
        mel.eval('cMuscle_makeMuscle(0);')
    except RuntimeError as exc:
        cmds.warning("Collar: Automatic Muscle conversion failed: {}. Use Deform > Muscle > Muscle Objects > Convert Surface to Muscle manually.".format(exc))
        return
    print("Collar: Muscle conversion command finished; verify collider in Maya.")



def collar_gui_connect(*_):

    collider = collar_gui_get_collider()
    if not collider:
        return

    # Check the selected collider, not the entire scene
    if not collar_gui_muscle_shapes(collider):
        cmds.warning(
            "Collar: Selected collider has no Muscle Object. "
            "Convert it first."
        )
        return

    # Do not click twice; original MEL connection
    # is not idempotent.
    collar_gui_run(connect_collar_collider, collider)



def collar_gui_saved_collider():
    """Read the collider reference persisted on the Collar group."""
    plug = "Collar_Clusters_grp.collarCollider"
    if not cmds.objExists(plug):
        return None
    nodes = cmds.listConnections(plug, source=True, destination=False) or []
    return (cmds.ls(nodes[0], long=True) or [None])[0] if nodes else None


def collar_gui_keepout_shapes():
    """Return KeepOut shapes beneath the Collar cluster group only."""
    root = "Collar_Clusters_grp"
    if not cmds.objExists(root):
        return []
    return cmds.listRelatives(root, allDescendents=True,
                              type="cMuscleKeepOut", fullPath=True) or []


def collar_gui_create_collision(*_):
    """Safe single-click workflow; never repeat the non-idempotent MEL connection."""
    collider = collar_gui_get_collider()
    if not collider:
        return
    if not cmds.objExists("Collar_Clusters_grp") or not cmds.objExists("Collar_Collision_crv"):
        cmds.warning("Collar: Run CREATE CURVE SETUP first.")
        return

    saved = collar_gui_saved_collider()
    collider_long = (cmds.ls(collider, long=True) or [collider])[0]
    if saved:
        if saved != collider_long:
            cmds.warning("Collar: This rig is already registered to another collider: {}. Stopped.".format(saved))
            return
        print("Collar: Collider already connected; skipping Muscle connection.")
        set_collar_keepout_directions()
        print("Collar: Collision setup already exists. No duplicate connection created.")
        return

    # An existing KeepOut rig without a saved reference might already be
    # connected. Do not blindly repeat Maya Muscle's MEL connection.
    existing_keepouts = collar_gui_keepout_shapes()
    if existing_keepouts:
        cmds.warning("Collar: KeepOuts already exist but no collider is registered. "
                     "Cannot safely auto-connect; inspect the existing setup first.")
        return

    if not collar_gui_muscle_shapes(collider):
        cmds.select(collider, replace=True)
        mel.eval("cMuscle_makeMuscle(0);")
        if not collar_gui_muscle_shapes(collider):
            cmds.warning("Collar: Muscle conversion could not be verified. Stopped.")
            return

    build_collar_keepouts()
    if not collar_gui_keepout_shapes():
        cmds.warning("Collar: KeepOut creation could not be verified. Stopped.")
        return

    # The registration happens only after the MEL connection returns.
    connect_collar_collider(collider)
    if collar_gui_saved_collider() != collider_long:
        cmds.warning("Collar: Collider connection was not registered. Stopped.")
        return
    set_collar_keepout_directions()
    print("Collar: CREATE COLLISION completed successfully.")


def collar_gui_mesh_shape(node):
    """Resolve a mesh shape or a transform with one visible polygon shape."""
    if not node:
        return None
    matches = cmds.ls(node, long=True) or []
    if len(matches) != 1:
        return None
    node = matches[0]
    if cmds.nodeType(node) == "mesh":
        return None if cmds.getAttr(node + ".intermediateObject") else node
    shapes = cmds.listRelatives(
        node, shapes=True, noIntermediate=True, fullPath=True, type="mesh"
    ) or []
    return shapes[0] if len(shapes) == 1 else None


def collar_gui_set_source(*_):
    selection = cmds.ls(selection=True, long=True, objectsOnly=True) or []
    shape = collar_gui_mesh_shape(selection[0]) if len(selection) == 1 else None
    if not shape:
        cmds.warning("Collar: Select one polygon mesh for the source.")
        return
    cmds.textFieldButtonGrp(COLLAR_GUI_SOURCE_FIELD, edit=True, text=shape)


def collar_gui_copy_skin_weights(*_):
    """Bind and transfer weights to the collider registered by Collision Setup."""
    source = cmds.textFieldButtonGrp(COLLAR_GUI_SOURCE_FIELD, query=True, text=True).strip()
    source_shape = collar_gui_mesh_shape(source)
    if not source_shape:
        cmds.warning("Collar: Set a valid Source Mesh first.")
        return

    collider_shape = collar_gui_mesh_shape(collar_gui_saved_collider())
    if not collider_shape:
        cmds.warning("Collar: Complete CREATE COLLISION with a valid polygon collider first.")
        return

    collider_history = cmds.listHistory(collider_shape, pruneDagObjects=True) or []
    if cmds.ls(collider_history, type="skinCluster"):
        cmds.warning("Collar: The registered collider already has a skinCluster. Stopped.")
        return
    if source_shape == collider_shape:
        cmds.warning("Collar: Choose a Source Mesh different from the registered collider.")
        return

    source_history = cmds.listHistory(source_shape, pruneDagObjects=True) or []
    source_skins = cmds.ls(source_history, type="skinCluster") or []
    if len(source_skins) != 1:
        cmds.warning("Collar: The Source Mesh must have exactly one skinCluster.")
        return
    source_skin = source_skins[0]
    influences = cmds.skinCluster(source_skin, query=True, influence=True) or []
    if not influences:
        cmds.warning("Collar: The Source Mesh skinCluster has no influences.")
        return
    if not cmds.undoInfo(query=True, state=True):
        cmds.warning("Collar: Enable Maya Undo before copying skin weights.")
        return

    # Bind in place so the existing Muscle Object and KeepOut links stay intact.
    cmds.undoInfo(openChunk=True, chunkName="Collar Copy Skin Weights")
    target_skin = None
    try:
        target_skin = cmds.skinCluster(influences, collider_shape, toSelectedBones=True)[0]
        cmds.copySkinWeights(
            sourceSkin=source_skin,
            destinationSkin=target_skin,
            surfaceAssociation="closestPoint",
            influenceAssociation="oneToOne",
            noMirror=True
        )
    except Exception:
        cmds.undoInfo(closeChunk=True)
        if target_skin:
            cmds.undo()
        raise
    else:
        cmds.undoInfo(closeChunk=True)
    print("Collar: Skin weights copied to the registered collider.")


def collar_gui_create_rig(*_):
    """Build POCI joints and manual controls in the original order."""
    if not cmds.objExists("Collar_Collision_crv"):
        cmds.warning("Collar: Create the Collar curve first.")
        return
    if not collar_gui_saved_collider():
        cmds.warning("Collar: Complete CREATE COLLISION first.")
        return
    build_collar_joints()
    if not cmds.objExists("Collar_Joints_grp"):
        cmds.warning("Collar: Joint setup did not complete. Stopped.")
        return
    build_collar_manual_ctrls()
    print("Collar: RIG SETUP finished.")


def select_collar_weight_joints(*_):
    import re as _re
    joints = [n for n in cmds.ls(type="joint") or []
              if _re.match(r"^Collar_\d+_jnt$", n.split("|")[-1])]
    joints.sort(key=lambda n: int(_re.search(r"Collar_(\d+)_jnt", n).group(1)))
    if not joints:
        cmds.warning("Collar: No Collar weight joints found.")
        return
    cmds.select(joints, replace=True)
    print("Collar: Selected {} weight joints.".format(len(joints)))


def collar_gui_build_curve_setup(*_):
    """Run all four existing curve setup operations in sequence."""
    # Do not start a partial build when this rig already exists.
    if cmds.objExists("Collar_Collision_crv") or cmds.objExists("Collar_Clusters_grp"):
        cmds.warning("Collar: Curve or cluster rig already exists. Skipping Curve Setup.")
        return
    create_collar_curve()
    if not cmds.objExists("Collar_Collision_crv"):
        return
    cmds.select("Collar_Collision_crv", replace=True)
    create_collar_clusters()
    if not cmds.ls("Collar_*_clsHandle"):
        cmds.warning("Collar: Cluster creation did not finish; stopped.")
        return
    create_collar_offset_groups()
    if not cmds.objExists("Collar_Clusters_grp"):
        return
    position_collar_offset_groups()
    print("Collar: Curve Setup complete.")



# Collider tuning - values belong to the registered cMuscleObject.
COLLAR_TUNING_WINDOW = "collarKeepOutTuningWindow"
COLLAR_TUNING_FIELDS = {}

def collar_keepout_shapes():
    groups = cmds.ls("Collar_*_Offset_grp", type="transform", long=True) or []
    found = []
    for group in groups:
        found.extend(cmds.listRelatives(
            group, allDescendents=True, type="cMuscleKeepOut", fullPath=True
        ) or [])
    return sorted(set(found))

def collar_find_keepout_attr(shape, candidates):
    attrs = cmds.listAttr(shape) or []
    normalized = {a.lower().replace("_", ""): a for a in attrs}
    for candidate in candidates:
        key = candidate.lower().replace("_", "")
        if key in normalized:
            return normalized[key]
    return None

COLLAR_TUNING_ATTRS = (
    ("Fat", ("fat",), 1.0),
    ("Sticky Strength", ("stickyStrength", "stickStrength"), 1.0),
    ("Sliding Strength", ("slidingStrength", "slideStrength"), 1.0),
)




def collar_get_muscle_object():

    global COLLAR_ACTIVE_COLLIDER

    main_grp = "Collar_Clusters_grp"

    if not cmds.objExists(main_grp):
        cmds.warning("Collar: Cluster group not found.")
        return None

    plug = main_grp + ".collarCollider"

    if not cmds.objExists(plug):
        cmds.warning("Collar: No saved collider reference.")
        return None

    connections = cmds.listConnections(
        plug,
        source=True,
        destination=False
    ) or []

    if not connections:
        cmds.warning("Collar: Collider reference is empty.")
        return None

    collider = connections[0]
    COLLAR_ACTIVE_COLLIDER = cmds.ls(collider, long=True)[0]

    shapes = cmds.listRelatives(
        collider,
        shapes=True,
        fullPath=True
    ) or []

    for shape in shapes:

        if cmds.nodeType(shape) == "cMuscleObject":
            return shape

        muscles = cmds.listConnections(
            shape,
            type="cMuscleObject"
        ) or []

        if muscles:
            return muscles[0]

    cmds.warning("Collar: No Muscle Object found on collider.")
    return None



def collar_apply_keepout_tuning(*_):

    muscle = collar_get_muscle_object()
    if not muscle:
        return

    muscles = [muscle]

    if not muscles:
        cmds.warning("Collar: No Muscle Object found.")
        return

    updated = 0

    for label, aliases, default in COLLAR_TUNING_ATTRS:

        # Read value from existing GUI field
        value = cmds.floatFieldGrp(
            COLLAR_TUNING_FIELDS[label],
            query=True,
            value1=True
        )

        attr = aliases[0]

        for muscle in muscles:

            plug = muscle + "." + attr

            try:
                if cmds.getAttr(plug, settable=True):
                    cmds.setAttr(plug, value)
                    updated += 1

            except Exception as e:
                cmds.warning(
                    "Could not set {}: {}".format(plug, e)
                )

    print(
        "Collar: Applied Muscle settings ({} attributes).".format(
            updated
        )
    )


def show_collar_keepout_tuning(*_):

    muscle = collar_get_muscle_object()
    if not muscle:
        return

    muscles = [muscle]

    if not muscles:
        cmds.warning("Collar: No Muscle Object found.")
        return

    if cmds.window(COLLAR_TUNING_WINDOW, exists=True):
        cmds.deleteUI(COLLAR_TUNING_WINDOW)

    win = cmds.window(
        COLLAR_TUNING_WINDOW,
        title="Collar | Collider Settings",
        sizeable=False,
        widthHeight=(370, 235)
    )

    cmds.columnLayout(
        adjustableColumn=True,
        rowSpacing=9,
        columnAttach=("both", 12)
    )

    cmds.text(
        label="COLLIDER SETTINGS",
        font="boldLabelFont",
        height=28
    )

    cmds.text(
        label="Adjust Muscle Collider attributes.",
        align="left"
    )

    for label, aliases, default in COLLAR_TUNING_ATTRS:

        value = default
        plug = muscles[0] + "." + aliases[0]

        if cmds.objExists(plug):
            try:
                value = cmds.getAttr(plug)
            except RuntimeError:
                pass

        COLLAR_TUNING_FIELDS[label] = cmds.floatFieldGrp(
            label=label,
            numberOfFields=1,
            value1=value,
            precision=3,
            adjustableColumn=2
        )

    cmds.button(
        label="APPLY COLLIDER SETTINGS",
        height=38,
        command=collar_apply_keepout_tuning
    )

    cmds.text(
        label="Recommended Fat value: 0.8 - 1.0",
        align="left"
    )

    cmds.showWindow(win)

    return win

def show_collar_collision_gui():
    if cmds.window(COLLAR_GUI_WINDOW, exists=True):
        cmds.deleteUI(COLLAR_GUI_WINDOW)
    win = cmds.window(COLLAR_GUI_WINDOW, title="Collar Collision Tool | v0.7",
                      sizeable=True, widthHeight=(390, 555))
    cmds.scrollLayout(childResizable=True)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=7, columnAttach=("both", 12))
    cmds.text(label="COLLAR COLLISION TOOL", height=30, font="boldLabelFont")
    cmds.text(label="Run steps from top to bottom. Save the scene first.", align="left")
    cmds.separator(height=10, style="in")

    cmds.frameLayout(label="1 | CURVE SETUP", collapsable=False, marginWidth=9, marginHeight=8)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=5)
    cmds.text(label="Enable Track Selection Order BEFORE selecting vertices.", align="left")
    cmds.button(label="CREATE CURVE SETUP", height=38,
                command=lambda *_: collar_gui_run(collar_gui_build_curve_setup))
    cmds.setParent("..")
    cmds.setParent("..")

    cmds.frameLayout(label="2 | COLLISION SETUP", collapsable=False, marginWidth=9, marginHeight=8)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=5)
    cmds.textFieldButtonGrp(COLLAR_GUI_COLLIDER_FIELD, label="Collider", text="",
                            buttonLabel="Set Collider", adjustableColumn=2,
                            buttonCommand=collar_gui_set_collider)
    cmds.button(label="CREATE COLLISION", height=38,
                command=lambda *_: collar_gui_run(collar_gui_create_collision))
    cmds.button(label="COLLIDER SETTINGS (Fat / Sticky / Sliding)", height=32,
                command=show_collar_keepout_tuning)
    cmds.text(label="Directions: 01 front, midpoint back, sides X+/X-.", align="left")
    cmds.setParent("..")
    cmds.setParent("..")

    cmds.frameLayout(label="3 | COLLIDER SKINNING", collapsable=False, marginWidth=9, marginHeight=8)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=5)
    cmds.textFieldButtonGrp(COLLAR_GUI_SOURCE_FIELD, label="Source Mesh", text="",
                            buttonLabel="Set Source", adjustableColumn=2,
                            buttonCommand=collar_gui_set_source)
    cmds.button(label="COPY SKIN WEIGHTS", height=38,
                command=lambda *_: collar_gui_run(collar_gui_copy_skin_weights))
    cmds.text(label="Optional. Copies weights to the registered collider.", align="left")
    cmds.setParent("..")
    cmds.setParent("..")

    cmds.frameLayout(label="4 | RIG SETUP", collapsable=False, marginWidth=9, marginHeight=8)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=5)
    cmds.button(label="CREATE RIG SETUP", height=38,
                command=lambda *_: collar_gui_run(collar_gui_create_rig))
    cmds.separator(height=8, style="in")
    cmds.button(label="SELECT COLLAR WEIGHT JOINTS", height=38,
                backgroundColor=(0.30, 0.46, 0.38), command=select_collar_weight_joints)
    cmds.setParent("..")
    cmds.setParent("..")
    cmds.separator(height=8, style="in")
    cmds.text(label="v0.7 - Optional collider skinning", align="center")
    cmds.showWindow(win)
    return win


# Loading this file defines the functions; run show_collar_collision_gui().
