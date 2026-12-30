---
name: see-motion
description: Use when making, changing, retargeting or judging any character animation or movement (walk, run, sprint, crouch, drawing, holding or using any weapon or tool, blows, bow, spear, shield, torch) in Unreal Engine, Blender or another engine, or when the user says a movement looks twisted, jerky, stiff, unnatural, or that an arm flies off. Also before telling the user that a movement is ready.
---

# See motion

You cannot watch video: you get single pictures. Stiffness, jerks and too wide a swing do not show on them. So record where the joints are in every frame, draw their paths, and compare the numbers with a neighbouring movement. Pictures confirm; they do not decide.

## Steps

1. **Record the joints 30 times a second** in the character's own space, in the running game, led by the real input: pelvis, chest, head, shoulders, elbows, hands, knees, feet. Add what he holds (blade, shield, flame) when it may touch him.
2. **Judge the whole body, not only the part complained of:** hips, trunk and head, then knees and feet, then arms and what he holds. A fault in the arms often begins in the hips.
3. **Draw one picture for each movement:** paths of fists, elbows and feet from the side and from above (a dot a frame: far apart is fast), and their speed over time.
4. **Compare with a neighbour, never only with "before":** run with walk, sprint with run, a new weapon with an approved one, ours with the raw recording of a man.
5. **Look at pictures close up** from the front, the side and behind, at the frames the numbers point to. For turning, also from above.
6. **Film every state the change can reach:** standing, walking, running, sprinting, crouched; passing from one into another, stopping, turning about; up and down a slope and stairs; light and heavy blow; bare hands and each thing; shield on the arm and on the back; torch.
7. **Turn a fault the user found into a check** that fails on the faulty version and passes on the cured one.
8. **Say plainly what was not filmed**, and let the user judge the living motion.

## What the numbers mean

| Seen in the data | What the user sees |
|---|---|
| Fist and elbow go at the same speed | The arm is stiff, swings from the shoulder as one piece |
| Fists stay high and hardly move | "He holds his hands at his chest" |
| Elbow much further behind the shoulder than in the walk | "The arm flies back" |
| A thing goes more than 3 cm into the body | The blade or shield passes through him |
| Belt things into the legs, fists into belt things | An axe at the belt cuts the thigh, the hand swings through it |
| A standing ankle lower or higher over the ground than on the flat (there about 8 cm) by more than 4 cm | The foot sinks into the ground or hangs over it |
| One frame's speed stands out from both neighbours | A jerk |
| Chest turns over about 250 degrees in a blow (good ones: 40 to 210) | "He spins like a top" |
| Upper arm or forearm rolled far beyond the recording | A wrung sleeve |
| The thing is 5 cm and more off the fist at rest (good: under 1) | He holds it at the wrist, not in the fist |
| A torch leans over 90 degrees | It hangs flame down |
| Wrist bent 25 degrees and more | A broken wrist |
| A knee goes 2 cm and more the wrong way | It bends backwards. In a blow it can also mean that the hips have turned off the foot: look at the frame |
| A knee falls over 10 cm inward (walking and running: under 5) | Knock-kneed, a twisted leg |
| Shins into each other | The legs pass through one another |
| Shoulders turn over 60 degrees against the hips (walking and running: 20 to 35) | He is wrung at the waist |
| Head over 50 degrees off the trunk | A broken neck |
| Hips or head jerk | The whole body shakes or drops: stairs, a bad passage between two movements |
| Trunk leans otherwise than in the neighbouring movement | He falls ahead, back or aside |
| A standing foot moves over the ground | Sliding |

These thresholds come from one hero; take the approved movements of the project as the measure.

## Tools

If the project is Vikings: Last Hearth, read `references/last-hearth.md`: everything is ready there. Otherwise:

1. **Record.** In Blender, for any armature or FBX:
   `blender -b --python-exit-code 1 --python scripts/blender_note.py -- <folder> <animation.fbx> [rig.json] [name]`
   Mixamo skeletons are known; for another give `rig.json`, `{"hand_r": "its name for the bone", ...}`. It stops and lists the bones when a name is missing.
   In Unreal, `scripts/film.py` with `look.ps1` is a worked example out of that game: keep `note`, `look_from` and `RIG` / `HELD` (names of bones and sockets), replace the input actions, the map and how a thing is given to him.
   In another engine write the same file: `paths.json` = `{"movement": [frame, ...]}`, 30 frames a second, centimetres, x to his left, y ahead, z up. A frame has a position for each bone; `turns` (quaternion xyzw, the bone lying along X) for clavicle, upperarm, lowerarm, hand; `feet` in the world; `floor` = ankle over the ground under it, for each foot (may be left out); `worn` = things at the belt, like `held`, by name (may be left out); `held` = `{"r": {"what": name, "ends": [one end, other end], "box": [middle, [three half sides as vectors]]}}`, the line of the thing through its grip and its bounding box.
2. **Count:** `python scripts/measure.py <folder> <accepted.json>`; exit code 2 when a number left the accepted movement. Add `approve` only after the user has said that they like this movement, never to silence a difference.
3. **Look at the worst moments:** `uv run --with pillow python scripts/close.py <folder> <picture.jpg>`: the frames the numbers point to, large, each with its reason (needs pictures named `<movement>_<frame, 3 digits>.jpg`). Open this one first. A reason is a question, not a verdict: say of each whether it really looks wrong.
4. **Draw:** `uv run --with pillow python scripts/trail.py <folder> <picture.jpg>`; without pictures of the frames it draws the paths and speeds alone.
5. After each change to arms, stances or blows compare **all** accepted movements (`look_check.ps1` is the example), before showing it.

The numbers tell that something changed or stands out, not that it is ugly: good blows also bend the wrist and jerk. Compare, then look.

Film the worst moments from three sides at once: run the same film with the camera turned (nothing in it may be random), as `look.ps1 -Around` does. What is hidden from one side shows from another.

Only to be looked at, not measured: cloth, hair, faces and fingers; animals and other bodies without two arms. For these film close up from three sides, every third frame, and say to the user that no number stands behind it. The body is counted as rounded sticks and a thing as its middle line (a shield as a disc), so "into the body" is right to about 3 cm: look at the frame. `blender_note.py` finds held things parented to a hand or finger bone, not those held by a constraint.

## What to watch for each kind of thing

| Thing | Film | Numbers and pictures that matter |
|---|---|---|
| One-handed: sword, axe, club, knife | take out, hold, put away, light and heavy blow | off the fist; wrist; forearm roll; chest turn |
| Two-handed: great axe, spear, staff, hammer | the same, and changing between one and two hands | nearest to the other hand (the second fist must stay on the haft); arm through the chest |
| Bow, crossbow | draw, aim, loose, put away; also moving and crouched | the string hand at the cheek; elbow in line with the arrow; bow arm straight, not locked; shoulders not raised |
| Shield | on the back, taken, guard, blow with it raised | edge against face, thigh and haft; elbow not behind the back |
| Torch, lamp | every stance, each other thing beside it, blows | flame away from head, beard, cloak and shield; how far it leans |
| Thrown: axe, spear, stone | wind-up, release, empty hand after | the thing leaves the fist at the fastest frame |
| Firearm | carry, aim, fire, reload | both hands on it; stock at the shoulder; eye on the line |
| Tool, load on the shoulder | work, walk with it, put it down | hands on it all the time; feet do not slide |

New kind of thing: find a real recording or film of a man using it first, record its numbers with `blender_note.py`, and take them as the measure.

## Mistakes already made

- Seven to nine frames, "before" beside "after": the sprint's arms flying back were missed. The walk beside it shows them at once.
- Checks passed and the user still saw the fault: the checks did not measure it.
- A change for one weapon was filmed only with that weapon; the torch hung head down and nobody had looked.
- A better recording is not always a better movement: the recorded sprint and crouch were refused. Show, and keep the former one at hand.
- A fault can hide in one state only: the torch stood upright beside the axe and hung head down with other hands. Film the state from the user's own picture.
