# Copyright 2025 Juergen Humt
# 
# This file is part of FreeCADwing.
# 
#
#     FreeCADwing, is free  software: you can redistribute it and/or modify
#     it under the terms of the GNU General Public License as published by the 
#     Free Software Foundation, either version 3 of the License or any later 
#     version.
# 
#     FreeCADwing is distributed in the hope that it will be useful,
#     but WITHOUT ANY WARRANTY; without even the implied warranty of
#     MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#     GNU General Public License for more details.
# 
#     You should have received a copy of the GNU General Public License along 
#     with FreeCADwing.  If not, see <http://www.gnu.org/licenses/>.
#
#     version v2.0.0
#

import os

# reads the text files that describe the wing:
#   wngProject.lis        next to the macros, says which work directory is used
#   <wkDir>/project.lis   all settings of the wing in this work directory

PRJ_FILE = 'wngProject.lis'
SET_FILE = 'project.lis'
TXT_KEYS = ('prjName', 'datFlName', 'prfl1Name', 'prfl2Name', 'template')
NUM_KEYS = ('ribThk', 'plankThk', 'prnScale', 'prnMargin', 'prnGap', 'prnNum')
OPT_KEYS = ('tipFlName', 'cutout', 'mirror', 'sweep', 'tipRib')   # may be missing
LST_KEYS = ('spar', 'aileron')     # any number of lines, also none


def rdKeyVal(flName, keys):
  """ yields line number, name and value of the lines  name = value """
  with open(flName, 'r') as inF:
    for k, inpLine in enumerate(inF, 1):
      inpLine = inpLine.split('#')[0].strip()    # the rest of the line is a comment
      if not inpLine:
        continue
      key, sep, val = [s.strip() for s in inpLine.partition('=')]
      if key not in keys or not val:
        raise ValueError(f'{flName}, line {k}: expected one of {", ".join(keys)} = value')
      yield k, key, val


def rdSpar(val):
  """
  xRoot, xTip, widthRoot, widthTip. x is the middle of the spar in % of the
  chord, or auto+d: d mm behind the position calculated by wngUtil.clltRib
  """
  tk = [s.strip() for s in val.split(',')]
  if len(tk) != 4:
    raise ValueError('4 values needed: xRoot, xTip, widthRoot, widthTip')
  pos = [('auto', float(s[4:] or 0)) if s.startswith('auto') else ('%', float(s)) for s in tk[:2]]
  return pos + [float(s) for s in tk[2:]]


def rdAileron(val):
  """ first rib, last rib, depth at the first rib, depth at the last rib (% of the chord) """
  tk = [s.strip() for s in val.split(',')]
  if len(tk) != 4:
    raise ValueError('4 values needed: first rib, last rib, depth at first rib, depth at last rib')
  jA, jB = int(tk[0]), int(tk[1])
  if not 0 <= jA < jB:
    raise ValueError('the last rib must be behind the first one')
  return [jA, jB, float(tk[2]), float(tk[3])]


def rdCutout(val):
  """ half width, depth at the root (both mm), start of the lowered upper side (% of the chord), thickness of the edge (mm) """
  tk = [float(s) for s in val.split(',')]
  if len(tk) != 4:
    raise ValueError('4 values needed: half width, depth, start of the lowered upper side, thickness of the edge')
  if tk[0] <= 0 or tk[1] <= 0 or not 0 < tk[2] < 100 or tk[3] < 0:
    raise ValueError('half width and depth must be larger than 0, the start between 0 and 100 %, the thickness not negative')
  return tk


def rdTipRib(val):
  """ distances of the ribs in the wing tip from the end of the outer section (mm) """
  tk = [float(s) for s in val.split(',')]
  if tk[0] <= 0 or any(b <= a for a, b in zip(tk[:-1], tk[1:])):
    raise ValueError('the distances must be larger than 0 and increase')
  return tk


def rdSweep(val):
  """ angle in degrees, half width of the center section at the leading edge (mm) """
  tk = [float(s) for s in val.split(',')]
  if len(tk) != 2:
    raise ValueError('2 values needed: angle, half width of the center section')
  if not 0 <= tk[0] < 45 or tk[1] < 0:
    raise ValueError('the angle must be between 0 and 45 degrees, the half width not negative')
  return tk


def rdOnOff(val):
  if val.lower() not in ('on', 'off'):
    raise ValueError('on or off needed')
  return val.lower() == 'on'


def rdPrjDat(flName=None):
  """
  returns a dictionary with all settings of the project. wkDir is returned as
  absolute path with a slash at the end, the file names are names in it
  """
  if flName is None:
    flName = os.path.join(os.path.dirname(os.path.abspath(__file__)), PRJ_FILE)

  wkDir = [val for k, key, val in rdKeyVal(flName, ('wkDir',))]
  if len(wkDir) != 1:
    raise ValueError(f'{flName}: exactly one line  wkDir = ...  needed, found {len(wkDir)}')
  # a relative path starts at the directory of the project file
  wkDir = os.path.join(os.path.dirname(os.path.abspath(flName)), os.path.expanduser(wkDir[0]))
  wkDir = os.path.join(os.path.normpath(wkDir), '')

  setName = wkDir + SET_FILE
  prjData = {'wkDir': wkDir, 'spar': [], 'aileron': []}
  for k, key, val in rdKeyVal(setName, TXT_KEYS + OPT_KEYS + NUM_KEYS + LST_KEYS):
    if key in prjData and key not in LST_KEYS:
      raise ValueError(f'{setName}, line {k}: {key} is given twice')
    try:
      if key == 'spar':
        prjData[key].append(rdSpar(val))
      elif key == 'aileron':
        prjData[key].append(rdAileron(val))
      elif key == 'cutout':
        prjData[key] = rdCutout(val)
      elif key == 'tipRib':
        prjData[key] = rdTipRib(val)
      elif key == 'sweep':
        prjData[key] = rdSweep(val)
      elif key == 'mirror':
        prjData[key] = rdOnOff(val)
      elif key in NUM_KEYS:
        prjData[key] = float(val)
      else:
        prjData[key] = val
    except ValueError as err:
      raise ValueError(f'{setName}, line {k}, {key}: {err}') from None

  missing = [key for key in TXT_KEYS + NUM_KEYS if key not in prjData]
  if missing:
    raise ValueError(f'{setName}: no entry for {", ".join(missing)}')
  if 'tipRib' in prjData and 'tipFlName' not in prjData:
    raise ValueError(f'{setName}: tipRib needs a wing tip, there is no entry tipFlName')
  for key in ('ribThk', 'prnScale'):
    if prjData[key] <= 0:
      raise ValueError(f'{setName}: {key} must be larger than 0')
  for key in ('datFlName', 'prfl1Name', 'prfl2Name', 'tipFlName'):
    if key in prjData and not os.path.isfile(wkDir + prjData[key]):
      raise FileNotFoundError(f'{setName}: {key} = {prjData[key]} not found in {wkDir}')
  return prjData
