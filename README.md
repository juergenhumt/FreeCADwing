FreeCADwing is open source software distributed under the GNU General Public License, version 3 or (at your option) any later version. The license text is in the file [General_Public_License_v3.txt](General_Public_License_v3.txt).

FreeCADwing is a sequence of macros for FreeCAD that allow you to generate a tapered wing, the wing ribs and place the ribs in a drawing which you can export as an svg file to create e.g. the input for a laser cutter. The ribs can be cut for spars and to accomodate the aileron or a control flap.


The program files are in a directory FreeCADwing. All files (macros, *.py and wngProject.lis) have to stay together in one directory. You need not change the macros and you need not copy anything to the FreeCAD macro directory: all settings are in text files.

- wngProject.lis, next to the macros, has a single entry, the work directory of the wing you want to build, e.g. wkDir = ex2
- project.lis, in each work directory, has the settings of this wing: names of the FreeCAD file, the geometry file and the profile files, thickness of the ribs, spars, ailerons and the layout of the drawing. The entries are explained in the file
- the wing geometry file, e.g. wDat19928.lis, has span, chords and number of ribs of the two wing sections
- the wing tip file, e.g. tipCorben.lis, is optional. It has cross-sections of a wing tip, which is added to the outer section. The columns are explained in the file

Four examples are included:

- ex1     tapered wing, ribs without cuts
- ex2     the same wing, ribs cut for the main spar and the aileron
- corben  wing of the Corben Super Ace with rounded tip, cut-out above the cockpit, two spars and aileron, in mm of the real aircraft, drawn at a scale of 0.12
- ar76    wing of the Arado Ar 76 with rounded tip, two spars and aileron, swept back, two different profiles, in mm of the real aircraft, drawn at a scale of 0.12

FreeCADwing was tested using FreeCAD version 1.0.2. With version 0.20.2 the loft of the outer wing section of ex1 and ex2 fails.

A)    Run the examples
Enter the example in wngProject.lis, start FreeCAD, then load and run the macros one after another:
- FreeCadWingStart.FCMacro  -> generates the two wing sections and lofts the profiles.
  The profile contours for the inner and outer section are read from a standard format
  *.dat file. A profile is placed at the start and a the end of each section, then the
  profiles are connected by a loft. At the point where the sections meet two identical
  profiles are created to give a continous contour. An existing FreeCAD file of the 
  project is replaced.
- FreeCadWingMkRib.FCMacro  -> generates the ribs by cutting the loft. The ribs are numbered 
  from 0 at the root to the tip. The rib where the sections meet is counted once.
- FreeCadWingCutSld.FCMacro -> makes solids from the ribs and cuts them for the spars and 
  the ailerons. Each rib is one object, which consists of the pieces between the cuts.
- FreeCadWingPrnSld.FCMacro -> places all ribs on a drawing page, or on several pages if
  one is not large enough. You can export the page to an svg file and move the individual 
  views around on the page.

Each macro saves the FreeCAD file. After a change of the settings run the first macro that is affected and those behind it again, they replace their old objects:
- profiles, span, chords, tip,
  cutout                          all macros
- number of ribs, tipRib          FreeCadWingMkRib, CutSld and PrnSld. The rib numbers of
                                  the aileron in project.lis may have to be changed, too
- ribThk, spar, aileron           FreeCadWingCutSld and PrnSld
- template, scale, margins        FreeCadWingPrnSld

When the examples are finished the skin is not visible, because FreeCadWingCutSld.FCMacro hides it to show the ribs. To see the skin and ribs together, make the skin transparent. Either select the lofts in the model tree (Loft, Loft001, ..., for corben also WingCutout and WingTip), make them visible with the space bar, right-click them, choose Appearance and set Transparency to about 70, or paste this into the Python console:

```python
for obj in App.ActiveDocument.findObjects('Part::Loft'):
    obj.ViewObject.Visibility = True
    obj.ViewObject.Transparency = 70

```

These "skins" are actually solid bodies filling the whole wing, not thin shells. That's why the ribs disappear inside them unless they are transparent. The spar and aileron cuts are only made in the ribs, so the skin has no gap at the aileron.


B)    Use FreeCADwing for your own projects
- create a new sub directory for your project and copy project.lis and the wing geometry
  file of an example to it.
- place the profile data files there. Note that the profile contour must be closed, thus 
  the value in the first data line (usually 1.000   0.000) must be the same as in the last 
  data line
- define the wing geometry in the geometry file (the file name is arbitrary). It contains 
  the data for both inner and outer wing section. The first number of each line counts, the
  rest is a comment. Line 0, the first line, is currently not used, the dihedral (degrees) 
  only with mirror = on. Outer 
  wing data start in line 8, after the first nRib.
- if the wing has a rounded tip create a file with its cross-sections and enter it as 
  tipFlName in project.lis. The tip is one solid. Without the entry tipRib it has no ribs
- tipRib in project.lis adds ribs in the rounded tip: their distances from the end of the 
  outer section. They are numbered behind the others. Spars, and ailerons that reach the last 
  rib of the outer section, run straight on into the tip and cut the ribs that are long enough
- if the trailing edge has a cut-out at the root enter cutout in project.lis: half width and
  depth in mm, the start of the lowered upper side in % of the chord and the thickness of 
  the edge in mm. Both profiles have to be the same. The spar positions refer to the chord without the cut-out
- with mirror = on in project.lis (default: off) FreeCadWingStart also adds both halves of the wing with
  dihedral (WingLeft, WingRight) and shows them instead of the flat half. They are only for 
  viewing: the ribs are made from the flat half, and the next macros hide the whole wing. To 
  see it again select WingLeft and WingRight in the model tree and press the space bar
- if the wing is swept back enter sweep in project.lis: the angle and the half width of the 
  center section at the leading edge. It is only used with mirror = on, which then also adds 
  the center section (WingCenter). The ribs are at right angles to the leading edge, so the 
  geometry file has the lengths along the leading edge and the flat half is built without sweep
- enter names, spars and ailerons in project.lis
- enter the directory in wngProject.lis and run the four macros

If you want to use the svg file as input to e.g. a laser cutter you have to set the line colour manually to rgb [255,0,0] which can be done in the print preferences.
