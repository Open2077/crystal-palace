"""r43: the Sky Port's moss (shared/moss.lua, client/moss.lua) in a stand-in game: made near the player, four pieces at a time at most,
kept when the game refuses for a while, taken away when they leave; the manifest names both files."""
import os
from lupa import lua54
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources", "crystal_palace", "")
L=lua54.LuaRuntime(unpack_returned_tuples=True)
L.execute('''
T=0; LOG={}; threads={}; handlers={}; cmds={}; props={}; nid=0; maxstep=0; stepn=0; refuse=false
function print(s) LOG[#LOG+1]=s end
function GetGameTimer() return T end
function Wait(ms) coroutine.yield(ms or 0) end
function CreateThread(f) threads[#threads+1]={co=coroutine.create(f),at=0} end
function AddEventHandler(n,f) handlers[n]=f end
function RegisterCommand(n,f) cmds[n]=f end
function GetCurrentResourceName() return "crystal_palace" end
pos={-15000,10600,15416}
Open77={character={position=function() return pos[1],pos[2],pos[3] end},props={create=function(o)
  if refuse then return nil,"world_unavailable" end
  assert(type(o.model)=="string" and o.model:find("%.mesh$") and o.position.x and o.scale.x and o.pitch and o.collision==false); nid=nid+1; props[tostring(nid)]=o; stepn=stepn+1; return tostring(nid) end,
  remove=function(id) assert(props[id],"removed twice"); props[id]=nil; return true end}}
function count() local n=0 for _ in pairs(props) do n=n+1 end return n end
function run(ms) local e=T+ms; while T<e do T=T+10; stepn=0; for _,t in ipairs(threads) do if coroutine.status(t.co)~="dead" and T>=t.at then local ok,w=coroutine.resume(t.co); assert(ok,w); t.at=T+(w or 0) end end; if stepn>maxstep then maxstep=stepn end end end
''')
L.execute(open(D+'shared/moss.lua',encoding='utf-8').read()); L.execute(open(D+'client/moss.lua',encoding='utf-8').read())
g=L.globals(); run=g.run
run(3000); assert g.count()==0,'far away: nothing'
g.refuse=True; L.execute('pos={-15000,10480,15416}'); run(8000); assert g.count()==0
g.refuse=False; run(9000); n=g.count(); print('in the lobby, 20 m south of the middle:',n,'pieces, at most',g.maxstep,'made at once'); assert n>100 and g.maxstep<=4
L.execute('pos={-15000,10530,15416}'); run(8000); print('at the north windows:',g.count()); assert g.count()>100
L.execute('pos={-15000,10500,15416}'); run(8000); print('in the middle:',g.count()); assert g.count()==237
g.cmds.cp_moss(0,L.table_from(['off'])); run(2000); assert g.count()==0; g.cmds.cp_moss(0,L.table_from(['on'])); run(8000); assert g.count()==237
L.execute('pos={-15000,10500,15040}'); run(3000); assert g.count()==0,'far below'
L.execute('pos={-15000,10500,15416}'); run(8000); g.handlers.onResourceStop('crystal_palace'); assert g.count()==0; run(3000); assert g.count()==0
print('\n'.join(L.globals().LOG.values())); print('MOSS OK')
m = open(D + 'open77.lua', encoding='utf-8').read()
assert 'shared_script "shared/moss.lua"' in m and 'client_script "client/moss.lua"' in m and '"world.props"' in m
print('MOSS TEST PASS')
