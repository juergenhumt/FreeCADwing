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

# reads the text file that says which wing is built: wngProject.lis,
# located in the same directory as this file and the macros

PRJ_FILE = 'wngProject.lis'
KEYS = ('wkDir', 'prjName', 'datFlName', 'prfl1Name', 'prfl2Name')


def rdPrjDat(flName=None):
  """
  returns a dictionary with the entries of the project file. wkDir is returned
  as absolute path with a slash at the end, the other entries are names in it
  """
  mcDir = os.path.dirname(os.path.abspath(__file__))
  if flName is None:
    flName = os.path.join(mcDir, PRJ_FILE)

  prjData = {}
  with open(flName, 'r') as inF:
    for k, inpLine in enumerate(inF, 1):
      inpLine = inpLine.split('#')[0].strip()    # the rest of the line is a comment
      if not inpLine:
        continue
      key, sep, val = [s.strip() for s in inpLine.partition('=')]
      if key not in KEYS or not val:
        raise ValueError(f'{flName}, line {k}: expected one of {", ".join(KEYS)} = value')
      if key in prjData:
        raise ValueError(f'{flName}, line {k}: {key} is given twice')
      prjData[key] = val

  missing = [key for key in KEYS if key not in prjData]
  if missing:
    raise ValueError(f'{flName}: no entry for {", ".join(missing)}')

  # a relative path starts at the directory of the project file
  wkDir = os.path.join(os.path.dirname(os.path.abspath(flName)), os.path.expanduser(prjData['wkDir']))
  prjData['wkDir'] = os.path.join(os.path.normpath(wkDir), '')
  for key in ('datFlName', 'prfl1Name', 'prfl2Name'):
    if not os.path.isfile(prjData['wkDir'] + prjData[key]):
      raise FileNotFoundError(f'{flName}: {key} = {prjData[key]} not found in {prjData["wkDir"]}')
  return prjData
