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

import re


def splitStr(inpStr, spltChrs="[,;:]"):
  # split up string after ,;: and blank
  inpStr = inpStr.strip()

  # replace any of ,;: with a blank
  str1 = re.sub(spltChrs,' ',inpStr)
  # replace multiple blanks by just one
  str2 = " ".join(str1.split())
  return str2.split()


def splitPrStr(inpStr):
#split up string after [{(,;:)}] and blank
#
  inpStr=inpStr.strip()
#replace any of ,;: with a blank
  str1= re.sub('[{(,;:)}]',' ',inpStr)
#replace multiple blanks by just one
  str2= " ".join(str1.split())
  return str2.split()



def rdWngDat(flName, jB):
# jB =0 -> inner      jB =1 ->outer
  inF = open(flName,'r')
  
  wDat = []
  while True:
    inpLine = inF.readline()
    if not inpLine:
       break
    tk=splitStr(inpLine)
    wDat.append(float(tk[0]))

  if (jB > 0.5):
    kOfs= 4
    wDat[2] = wDat[3]  # inner end is tip of inner segment
    wDat[3] = wDat[1]  # outer end is wing span

    for k in range(4,8):
      wDat[k]=wDat[k+kOfs]

  wDat[8] = wDat[3] - wDat[2]
  inF.close()
  return wDat


def rdTipDat(flName):
# cross-sections of the wing tip: z, xLE, xTE, thickness in %, lift
# z is the distance to the end of the outer section and has to increase
  tDat = []
  with open(flName,'r') as inF:
    for k, inpLine in enumerate(inF, 1):
      tk = splitStr(inpLine.split('#')[0])
      if not tk:
        continue
      if len(tk) != 5:
        raise ValueError(f'{flName}, line {k}: 5 values needed: z, xLE, xTE, thk, lift')
      try:
        z, xLE, xTE, thk, lift = [float(t) for t in tk]
      except ValueError as err:
        raise ValueError(f'{flName}, line {k}: {err}') from None
      if z <= (tDat[-1][0] if tDat else 0) or xTE <= xLE or thk <= 0:
        raise ValueError(f'{flName}, line {k}: z must increase, xTE be larger than xLE and thk larger than 0')
      tDat.append([z, xLE, xTE, thk, lift])
  if not tDat:
    raise ValueError(f'{flName}: no cross-sections')
  return tDat


def rdObjDat2(flName):
  print('reading ' + flName)
# jB =0 -> inner      jB =1 ->outer
  inF = open(flName,'r')

  wDat = []
  while True:
    inpLine = inF.readline()
    if not inpLine:
       break
    tk=splitStr(inpLine)
    if len(tk) > 2:
        wD = []
        wD.append(int(tk[2]))
        wD.append(int(tk[0]))
        wD.append(tk[1])
        wDat.append(wD)


  inF.close()
  wDatS = sorted(wDat) 

  return wDatS
