"""r44: the moving walkways (shared/walkways.lua, client/walkways.lua) in a stand-in game whose legs pull a body back to its own pace, as the
game's do: on every belt one is carried the right way, at the belt's speed, standing and walking, at any frame rate; beside the belts and
over the newels nobody is; without rtti a standing body is placed along; the manifest names both files."""
import json
import os
from lupa import lua54
H = os.path.dirname(os.path.abspath(__file__))
D = os.environ.get('CPRES') or os.path.join(H, '..', 'resources', 'crystal_palace', '')
MOCK = '''
T=0.0; LOG={}; threads={}; cmds={}; handlers={}; refs={}; nref=0; keys={}; FPS=60
V={x=0,y=0,z=0,vx=0,vy=0,fx=0,fy=1,grounded=true,alive=true,inVehicle=false}   -- the body
LEGS={pull=30.0,acc=20.0,walk=3.6,run=6.4}; PEND={}; LAG=1; NORTTI=false; DEAF=false; TP=0
function print(s) LOG[#LOG+1]=s end
function GetGameTimer() return T end
function Wait(ms) coroutine.yield(ms or 0) end
function CreateThread(f) threads[#threads+1]={co=coroutine.create(f),at=0} end
function AddEventHandler(n,f) handlers[n]=f end
function RegisterCommand(n,f) cmds[n]=f end
function GetCurrentResourceName() return "crystal_palace" end
local function ref(k,o) nref=nref+1; refs[nref]={k=k,o=o}; return nref end
HIST={}
Open77={character={state=function() local h=HIST[#HIST] or V
    return {position={x=V.x,y=V.y,z=V.z},velocity={x=h.vx,y=h.vy,z=0},forward={x=V.fx,y=V.fy,z=0},grounded=V.grounded,crouched=false,inWorkspot=V.sits==true,alive=V.alive,vehicle={mounted=V.inVehicle},yaw=0} end},
  input={isDown=function(k) return keys[k]==true end,isCaptured=function() return false end,axis=function() return 0 end},
  players={isSprinting=function() return keys.SHIFT==true and (keys.W or keys.S or keys.A or keys.D) and true or false end},
  travel={teleport=function(x,y,z,yaw) TP=TP+1; V.x,V.y,V.z=x,y,z; return true end},
  rtti={gameInstance=function() return ref("game") end,
    call=function(c,f,i,...) local a={...}
      if f=="GetPlayer;GameInstance" then assert(refs[a[1]].k=="game"); return ref("player") end
      assert(c=="entEntity" and f=="QueueEvent" and refs[i].k=="player" and refs[a[1]].k=="ev")
      local e=refs[a[1]].o; assert(e.id=="impulse" and e.impulse.Z==0.0); PUSHES=(PUSHES or 0)+1
      if not DEAF then PEND[#PEND+1]={x=e.impulse.X,y=e.impulse.Y} end return nil end,
    new=function(c,o) assert(c=="PSMImpulse"); return ref("ev",o) end,
    release=function(r) assert(refs[r],"released twice"); refs[r]=nil; return true end}}
function live() local n=0 for _ in pairs(refs) do n=n+1 end return n end
function frame()
  local dt=1.0/FPS; T=T+dt*1000
  for _,t in ipairs(threads) do if coroutine.status(t.co)~="dead" and T>=t.at then local ok,w=coroutine.resume(t.co); assert(ok,w); t.at=T+(tonumber(w) or 0) end end
  -- the legs: to what the keys ask for
  local f=(keys.W and 1 or 0)-(keys.S and 1 or 0); local s=(keys.D and 1 or 0)-(keys.A and 1 or 0); local n=math.sqrt(f*f+s*s); local pace=(keys.SHIFT and LEGS.run or LEGS.walk)
  local wx,wy=0,0; if n>0 then wx=(V.fx*f+V.fy*s)/n*pace; wy=(V.fy*f-V.fx*s)/n*pace end
  local dx,dy=wx-V.vx,wy-V.vy; local d=math.sqrt(dx*dx+dy*dy); local a=(n>0 and math.sqrt(V.vx^2+V.vy^2)<pace) and LEGS.acc or LEGS.pull
  if V.grounded and d>1e-6 then local k=math.min(1,a*dt/d); V.vx=V.vx+dx*k; V.vy=V.vy+dy*k end
  for _,p in ipairs(PEND) do V.vx=V.vx+p.x; V.vy=V.vy+p.y end PEND={}
  table.insert(HIST,1,{vx=V.vx,vy=V.vy}); HIST[LAG+1]=nil
  V.x=V.x+V.vx*dt; V.y=V.y+V.vy*dt
end
function put(x,y,z) V.x,V.y,V.z,V.vx,V.vy=x,y,z,0,0; PEND={}; HIST={} end
'''


def game(**kw):
    L = lua54.LuaRuntime(unpack_returned_tuples=True)
    L.execute(MOCK)
    if kw.get("nortti"):
        L.execute("Open77.rtti=nil")
    for f in ("shared/station.lua", "shared/walkways.lua", "client/walkways.lua"):
        L.execute(open(D + f, encoding="utf-8").read())
    return L


fails = 0


def check(name, ok, detail=None):
    global fails
    fails += 0 if ok else 1
    print("  %s  %s%s" % ("PASS" if ok else "FAIL", name, "" if ok or detail is None else "  -- " + str(detail)))


L = game()
g = L.globals()
W = g.CrystalPalace.walkways
LST = [dict(w) for w in W.list.values()]
check("ten walkways, %d m of belt" % sum(2 * w["length"] for w in LST), len(LST) == 10 and all(w["length"] > 150 for w in LST))
check("they are off where the walkways are not", W.nearest(0, 0, 0)[0] is None if isinstance(W.nearest(0, 0, 0), tuple) else W.nearest(0, 0, 0) is None)


def place(w, side, s, out=0.82):
    """side 1: the belt along d (at its right hand); s metres from where one gets on it"""
    a = s if side > 0 else w["length"] - s
    return w["x"] + w["dx"] * a + w["dy"] * out * side, w["y"] + w["dy"] * a - w["dx"] * out * side


def ride(L, w, side, keys=(), look=None, fps=60, lag=1, pull=30.0, secs=400, s0=2.6, out=0.82, still=True):
    g = L.globals()
    x, y = place(w, side, s0, out)
    g.put(x, y, w["z"])
    g.FPS, g.LAG, g.LEGS.pull = fps, lag, pull
    f = look or (w["dx"] * side, w["dy"] * side)
    g.V.fx, g.V.fy = f
    for k in ("W", "A", "S", "D", "SHIFT"):
        g["keys"][k] = k in keys
    t0, vmax, trace = g.T, 0.0, []
    for i in range(int(secs * fps)):
        g.frame()
        a = (g.V.x - w["x"]) * w["dx"] + (g.V.y - w["y"]) * w["dy"]
        s = a if side > 0 else w["length"] - a
        v = (g.V.vx * w["dx"] + g.V.vy * w["dy"]) * side
        trace.append((s, v))
        if s > w["length"] + 2 or (still and i > fps * 20 and abs(v) < 0.02):
            break
    return (g.T - t0) / 1000.0, trace


print("== standing on a belt: carried to its end and set down on the plate")
for w in LST:
    for side in (1, -1):
        t, tr = ride(L, w, side)
        s_end, top = tr[-1][0], max(v for _s, v in tr)
        mid = [v for s, v in tr if 30 < s < w["length"] - 34]
        ok = w["length"] - 2.2 < s_end < w["length"] + 0.2 and all(abs(v - 5.0) < 0.15 for v in mid) and top < 5.6
        if side == 1 or not ok:
            check("%s to %s: %.0f m in %.0f s, set down %.1f m from the end, %.2f m/s in the middle" % (w["id"], w["far" if side > 0 else "near"], w["length"], t, w["length"] - s_end, sum(mid) / len(mid)), ok,
                  (s_end, top, min(mid), max(mid)))
lat = [abs((g.V.x - LST[-1]["x"]) * LST[-1]["dy"] - (g.V.y - LST[-1]["y"]) * LST[-1]["dx"])]
check("nobody is pushed sideways", abs(lat[0] - 0.82) < 0.02, lat)
print("== walking on it, against it, across it")
w = LST[0]
L.execute("put(%f,%f,%f)" % (w["x"] + 300 * 0 + 3.2, w["y"] - 40, w["z"]))
t, tr = ride(L, w, 1, keys=("W",))
mid = [v for s, v in tr if 40 < s < w["length"] - 40]
check("walking adds one's own pace: %.1f m/s, %.0f s for %.0f m" % (sum(mid) / len(mid), t, w["length"]), all(8.2 < v < 9.0 for v in mid), (min(mid), max(mid)))
t, tr = ride(L, w, 1, keys=("S",), secs=8, s0=120)
check("walking against it: still carried on, slower (%.1f m/s)" % tr[-1][1], 1.0 < tr[-1][1] < 1.9, tr[-1])
t, tr = ride(L, w, 1, keys=("W", "SHIFT"), secs=12, s0=60)
check("running on it: %.1f m/s" % tr[-1][1], 10.8 < tr[-1][1] < 11.9, tr[-1])
# their own pace is learnt on plain floor: a slower walker, then on the belt
L.execute("LEGS.walk=2.4")
g.put(w["x"] + 3.6 * w["dy"], w["y"] - 3.6 * w["dx"], w["z"])
g.V.fx, g.V.fy = w["dx"], w["dy"]
for k in ("W", "A", "S", "D", "SHIFT"):
    g["keys"][k] = k == "W"
for i in range(60 * 6):
    g.frame()
t, tr = ride(L, w, 1, keys=("W",), secs=14, s0=40)
check("a slower walker's pace is seen on plain floor first: %.1f m/s on the belt" % tr[-1][1], 7.1 < tr[-1][1] < 7.7, (tr[-1], g.CrystalPalace.walkwaysClient.pace.walk))
L.execute("LEGS.walk=3.6")
print("== any machine")
for fps, lag, pull in ((30, 1, 30), (30, 2, 45), (45, 2, 20), (60, 2, 60), (144, 1, 30), (144, 2, 12)):
    t, tr = ride(L, LST[3], 1, fps=fps, lag=lag, pull=pull)
    mid = [v for s, v in tr if 32 < s < LST[3]["length"] - 36]
    check("%d frames a second, %d late, legs %d m/s2: %.2f..%.2f m/s" % (fps, lag, pull, min(mid), max(mid)), all(abs(v - 5.0) < 0.35 for v in mid))
print("== beside them")
for nm, out in (("over the middle newels", 0.0), ("on the floor beside them", 2.1)):
    t, tr = ride(L, w, 1, secs=3, s0=100, out=out)
    check("%s: nobody is moved" % nm, abs(tr[-1][0] - 100) < 0.01, tr[-1])
L.execute("V.z=V.z+40")
n0 = g.PUSHES
x, y = place(w, 1, 100)
L.execute("put(%f,%f,%f)" % (x, y, w["z"] + 3.0))
for i in range(60):
    g.frame()
check("three metres over a belt: nothing", g.PUSHES == n0)
L.execute("put(%f,%f,%f); V.inVehicle=true" % (x, y, w["z"]))
for i in range(60):
    g.frame()
check("in a vehicle: nothing", g.PUSHES == n0)
L.execute("put(%f,%f,%f); V.inVehicle=false; V.sits=true" % (x, y, w["z"]))
for i in range(60):
    g.frame()
check("in a posture of the game's (sitting, an emote): nothing", g.PUSHES == n0)
L.execute("V.sits=false")
L.execute("V.inVehicle=false; V.x=0; V.y=0; V.z=0")
for i in range(300):
    g.frame()
check("no reference to the game left open", g.live() == 0, g.live())
print("== a game that does not take the pushes, a game without rtti: placed along while standing")
for nm, kw, pre in (("deaf to them", {}, "DEAF=true"), ("no Open77.rtti", {"nortti": True}, "")):
    K = game(**kw)
    K.execute(pre or "local _=0")
    t, tr = ride(K, w, 1, secs=30, still=False)
    k = K.globals()
    check("%s: %.0f m in 30 s, %d placings" % (nm, tr[-1][0], k.TP), tr[-1][0] > 110 and k.TP > 1000, tr[-1])
    t, tr = ride(K, w, 1, secs=3, s0=100, keys=("W",))
    check("%s: walking, they use their own legs" % nm, 3.2 < tr[-1][1] < 4.0, tr[-1])
print("\n".join(str(v) for v in list(g.LOG.values())[:6]))
m = open(D + "open77.lua", encoding="utf-8").read()
check("the manifest names both files and the permission", 'shared_script "shared/walkways.lua"' in m and 'client_script "client/walkways.lua"' in m and '"rtti.native"' in m)
print("WALKWAYS TEST " + ("PASS" if not fails else "FAIL (%d)" % fails))
raise SystemExit(1 if fails else 0)
