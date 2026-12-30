# Vikings: Last Hearth

From the working copy (about a minute each, up to three at once; they change nothing in the project):

    powershell -NoProfile -ExecutionPolicy Bypass -File Tools\look.ps1 -Thing Sword          # take out, hold, put away
    ... -Thing Sword -Walk | -Low | -Shield      # the same walking, in the crouch, with the shield on his arm
    ... -Thing Hands -Run                        # walk, run and sprint side by side
    ... -Thing Sword -Change                     # walk into run into sprint, stopping, down and up, turning about
    ... -Thing Sword -Slope                      # up and down a slope of 20 degrees and stairs
    ... -Foe                                     # an enemy comes at him and fights: the numbers are the enemy's
    ... -Around                                  # with any of them: the worst moments from three sides (three games at once: run it alone)
    ... -Thing Sword -Blow                       # light and heavy blow standing, running, from the crouch
    powershell -NoProfile -ExecutionPolicy Bypass -File Tools\look_check.ps1                  # everything accepted, says only what differs

`-Thing` is Axe, Hands (bare, only with `-Run`), or the name of any item that can be held: `Content/Items/DA_Item_<Thing>`. A torch goes into the left hand beside the axe; `-Knife` puts the knife there instead. `-Project <folder>` films another copy.

It prints `WORST:` (the worst moments, large: open it first), `SHEET:` (pictures), `PATHS:` (paths, speeds), the numbers, and `DIFFERS:` for each number that left the accepted movement. Open the pictures too.

**Accepted movements** lie in `Tools/look/approved/*.json`. Add `-Approve` only after the user has said that they like this movement, never to silence a difference. Run `look_check.ps1` after every change to arms, stances or blows, before showing it: a cure for one thing has broken another before.

The numbers tell that something changed or stands out, not that it is ugly: accepted blows also bend the wrist and move jerkily. Compare, then look.

Not covered: settlers (there are none yet); hens (they have no skeleton) and cloth, only to be looked at; chopping and carrying.

Known and not yet put before the user as a task: walking down stairs his fists jerk and the foot sinks about 6 cm.
