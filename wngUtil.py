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
import numpy as np
import scipy.optimize as sp
import FreeCAD as App


# Each macro marks its objects with the property WngStep, so that the following
# macros find them, and a macro that is run again can replace its old objects:
#   loft, end     lofts and end profiles of the sections   FreeCadWingStart
#   cutout        wing at the cut-out of the trailing edge,
#                 its cross-sections and the full root rib FreeCadWingStart
#   tip           wing tip and its cross-sections          FreeCadWingStart
#   whole         both halves of the wing with dihedral    FreeCadWingStart
#   rib           ribs, flat                               FreeCadWingMkRib
#   cut           ribs, solid and cut                      FreeCadWingCutSld
#   prn           drawing                                  FreeCadWingPrnSld
STEPS = ('loft', 'end', 'cutout', 'tip', 'whole', 'rib', 'cut', 'prn')


def mark(obj, step, ribNo=None):
  if 'WngStep' not in obj.PropertiesList:
    obj.addProperty('App::PropertyString', 'WngStep', 'FreeCADwing', 'made by this step of FreeCADwing')
  obj.WngStep = step
  if ribNo is not None:
    setRibNo(obj, ribNo)
  return obj


def setRibNo(obj, ribNo):
  if 'RibNo' not in obj.PropertiesList:
    obj.addProperty('App::PropertyInteger', 'RibNo', 'FreeCADwing', 'number of the rib, 0 = root')
  obj.RibNo = ribNo


def marked(doc, *steps):
  return [obj for obj in doc.Objects if getattr(obj, 'WngStep', '') in steps]


def ribList(doc, *steps):
  # the ribs from root to tip
  return sorted([obj for obj in marked(doc, *steps) if 'RibNo' in obj.PropertiesList], key=lambda obj: obj.RibNo)


def lofts(doc):
  # all parts of the flat half of the wing, which the ribs are cut from
  return [obj for obj in marked(doc, 'loft', 'cutout', 'tip') if obj.isDerivedFrom('Part::Loft')]


def delSteps(doc, first):
  # removes the objects of the step first and of all steps behind it
  steps = STEPS[STEPS.index(first):]
  for name in [obj.Name for obj in reversed(marked(doc, *steps))]:
    if doc.getObject(name):      # a page takes its views along
      doc.removeObject(name)


def prjFile(prjData):
  return prjData['wkDir'] + prjData['prjName'] + '.FCStd'


def findDoc(prjData):
  for doc in App.listDocuments().values():
    if doc.FileName and os.path.realpath(doc.FileName) == os.path.realpath(prjFile(prjData)):
      return doc
  return None


def openDoc(prjData, step, macro):
  """
  the document of the project, which is opened if necessary. It must contain
  objects of the given step, which are made by macro
  """
  doc = findDoc(prjData)
  if doc is None:
    if not os.path.isfile(prjFile(prjData)):
      raise FileNotFoundError(f'{prjFile(prjData)} not found, run {macro} first')
    doc = App.openDocument(prjFile(prjData))
  App.setActiveDocument(doc.Name)
  if not marked(doc, step):
    raise RuntimeError(f'nothing to work on in {prjFile(prjData)}, run {macro} first')
  return doc


def cutPrfl(pnts, c, x0, tEdge):
  """
  shortens a profile of length 1 to the length c < 1. pnts are the points of its
  contour from the trailing edge along the upper side to the leading edge and back
  along the lower side. In front of x0 nothing is changed. Behind it the lower
  side is kept and the upper side is lowered, so that the profile has about the
  thickness tEdge at c, or its own one if that is smaller. The edge is rounded.
  The points move smoothly, so that the knots of the spline through pnts can be kept
  """
  if 2*(1 - c) >= 0.95*(1 - x0):
    raise ValueError(f'cutout: too deep, at most {47.5*(1 - x0):.1f} % of the chord if the upper side is lowered from {100*x0:g} % on')
  x, y = np.array([p.x for p in pnts]), np.array([p.y for p in pnts])
  jLE = int(np.argmin(x))
  yUp = lambda xx: np.interp(xx, x[jLE::-1], y[jLE::-1])
  # the contour is closed, the first point is also the end of the lower side
  yLo = lambda xx: np.interp(xx, np.append(x[jLE:], x[0]), np.append(y[jLE:], y[0]))

  xNew = x - (1 - c)*(np.clip(x - x0, 0, None)/(1 - x0))**2
  thk  = yUp(c) - yLo(c)
  tEnd = thk*tEdge/(thk**4 + tEdge**4)**0.25       # smooth transition to the smaller one
  yU   = yUp(xNew) - (thk - tEnd)*(np.clip(xNew - x0, 0, None)/(c - x0))**1.2
  yL   = yLo(xNew)
  # rounding: half an ellipse of the length tEnd/2
  u    = np.clip((xNew - c)/(0.5*tEnd) + 1, 0, 1) if tEnd > 0 else np.where(xNew < c, 0, 1)
  half = 0.5*(yU - yL)*np.sqrt(1 - u**2)
  yNew = 0.5*(yU + yL) + np.where(np.arange(len(x)) <= jLE, half, -half)
  return [App.Vector(float(xx), float(yy), 0) for xx, yy in zip(xNew, yNew)]


def clltRib(doc, cList, plankThk):
  """
  finds chord and position of the largest thickness for the ribs in cList and
  writes them to sclRib.lis in the directory of the FreeCAD file
  """
  oF = open(os.path.join(os.path.dirname(doc.FileName), 'sclRib.lis'),'w')
  apcP = App.Console.PrintMessage

  scData = []
  
  hdrStr = "objNm                 parStgPnt      ribLen      xMx        fMx\n"
  oF.write(hdrStr)
  
  # the nose planking is on the upper and lower side
  # so 2*plankThk have to be subtracted from the hight
  zMin = 1.0e3; zMax=-1;
  jzMin = -1; jzMax = -1;


  tLs2 = 2*plankThk
  lEnd = len(cList)  # -1
  for j in range(lEnd):
    c5 = cList[j]
    objNm = c5.FullName
    apcP(str(j) + ' #  ' + objNm + '\n')

    c5ec = c5.Shape.Edges[0].Curve
    z5 = c5ec.EndPoint[2]
    if z5 < zMin:
      zMin = z5  
      cMin = c5ec
      jzMin = j
       
    if z5 > zMax:
      zMax = z5  
      cMax = c5ec
      jzMax = j


    nwItm=[]

  # below tFncX is used to find the parameter for the upper part of the curve
  # where the x value is the same as on the lower curve. i.e. the point vertically
  # above the one on the lower part of the rib curve
    jEx1 = -1
    if jEx1 > 0:
      x=0.4;
      
      vL_ = c5ec.value(x)
      xL = vL_[0]
      zL = vL_[1]
      
      a=0.51; b=1.0; tol=1.0e-5; 
      res = sp.minimize_scalar(tFncX, bracket=(a,b), args=(c5ec,vL_[0]), method='Golden')
      zU_ =c5ec.value(res.x)
      xU = zU_[0]
      zU = zU_[1]
      
      outStr=f'{j:3d} {objNm:s}   res.x-> {res.x:10.5e}\n'
      apcP(outStr)
      # oF.write(outStr)
    
      outStr=f'xU  - xL -> {xU:10.5e} - {xL:10.5e}\n'
      apcP(outStr)

    # below the parameter for the stagnation point of the profile is found
    aL=0.47; bL=0.53; dmy=0.0
    res = sp.minimize_scalar(fndMinParX, bracket=(aL,bL), args=(c5ec,dmy), method='Golden')  
    xLen = c5ec.value(float(0.0))[0]
    xStgPnt = res.x
    #  outStr=f'## xRet {res.x:10.5e}  fRet {str(res):s}\n' # {res.f:10.5e}\n'
    outStr=f'{objNm:23s}   parStagPnt  {res.x:10.5e}  xLen {xLen:10.3f}' # {res.f:10.5e}\n'
    outS2 = f'{j:3d} {objNm:23s}  {xStgPnt:12.4e} {xLen:10.3f}' # {res.f:10.5e}\n'
  #  apcP(outStr)
  #   oF.write(outStr)
  # hdrStr = "objNm       parStgPnt             xLen"
    nwItm.append(objNm);   nwItm.append(res.x);   nwItm.append(xLen)
    
  
  # bL below is calculated such that its parameter is slightly
  # past the stagnation point
    aL= 0.3; bL= 1.05*xStgPnt; dmy=0.0
    res = sp.minimize_scalar(tFncXZ, bracket=(aL,bL), args=(c5ec), method='Golden')
    u= res.x;  zdMx = -res.fun
    outStr= outStr + f'  xMx {u:12.6e}  fMx {-res.fun:10.5f}\n'
    outS2 = outS2 +  f'  {u:12.6e}  {zdMx:10.5f}'
    nwItm.append(u);  nwItm.append(zdMx); 
    # calculate the scale factor necessary so that the nose part of the profile
    # is an amount of t [mm] smaller than the outer rib contour
    zScFc = (zdMx - tLs2)/zdMx
    outS2 = outS2 + f'  {zScFc:12.8e}\n'
    nwItm.append(zScFc)
  
    scData.append(nwItm)
      
    apcP(outStr)
    oF.write(outS2)
  
  # xMin is the root rib, since it is the rib at zMin.
  # These are the spar positions called auto in project.lis
  xMin = scData[jzMin][3]*scData[jzMin][2]
  xMax = (1.0 - scData[jzMax][3])*scData[jzMax][2]

  outS= f'  jzMax={jzMax:4d}  vmax={scData[jzMax][3]:9.5f}  xmax={scData[jzMax][2]:5.2f}    jzMin={jzMin:4d}    vmin ={scData[jzMin][3]:9.5f} xmin={scData[jzMin][2]:5.2f}\n'
  apcP(outS)
  oF.write(outS)
  outS= f'  xMax={xMax:8.2f}   xMin={xMin:8.2f}    zMax={zMax:8.2f}   zMin={zMin:8.2f}\n'
  apcP(outS)
  oF.write(outS)
  oF.close()
  return scData, xMin, xMax


def tFncX(pX, prm1=0, prm2=0, prm3=0):
# finds the point on the upper rib curve of the
# same x value as that on the lower i.e. two points
# on the rib curve connected by a vertical line.
# this is needed since that position can not be 
# calculated, as the stagnation point is not at
# par= 0.5. 
#  pX     value of parameter on upper rib curve 
#  prm1   the rib curve
#  prm2   x value on lower rib curve
  xR = abs(prm1.value(pX)[0] - prm2)
  return xR


def fndMinParX(x, prm1=0, prm2=0, prm3=0):
# finds the parameter along the rib curve
# where upper curve begins  
  vL = prm1.value(x)
  return abs(vL[1])


def fndMaxThk(wngCrv):
#  finds the point of maximum profile thickness
  aL=0.3; bL=0.49; dmy=0.0
  res = sp.minimize_scalar(tFncXZ, bracket=(aL,bL), args=(wngCrv,dmy), method='Golden')
  return [res.x, res.fun]
    

def tFncXZ(x, prm1=0, prm2=0, prm3=0):
  vL_ = prm1.value(x)
  xL = vL_[0]
  zL = vL_[1]
  
  a=0.51; b=1.0; tol=1.0e-5; 
  res = sp.minimize_scalar(tFncX, bracket=(a,b), args=(prm1,vL_[0]), method='Golden')
  vU_ =prm1.value(res.x)
  xU = vU_[0]
  zU = vU_[1]
  
  zRet = -abs(zU - zL);
  return zRet
