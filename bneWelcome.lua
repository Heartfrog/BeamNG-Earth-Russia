-- Optional Earth HUD, registered by the launcher's temporary modScript.
local M = {}
local function read(key) return jsonReadFile('/bneWelcome/' .. key .. '.json') end
local cell, rows, countries, cache
local last, pending, elapsed = nil, nil, 0

local function inside(rings, x, y)
  local hit = false
  for _, ring in ipairs(rings) do
    local a,b = ring[1],ring[2]
    for j=3,#ring,2 do
      local c,d = ring[j],ring[j+1]
      if (b>y) ~= (d>y) and x < a+(y-b)*(c-a)/(d-b) then hit = not hit end
      a,b = c,d
    end
  end
  return hit
end

local function lookup(x,y)
  local key = math.floor(x/5)..'_'..math.floor(y/5)
  if key ~= cell then
    cell,rows,cache = key,read('g'..key) or {},{}
  end
  for _,r in ipairs(rows) do
    if x>=r[1] and y>=r[2] and x<=r[3] and y<=r[4] then
      local i = r[5]
      cache[i] = cache[i] or read(i) or {}
      if inside(cache[i],x,y) then return r end
    end
  end
end

local render = [=[
(function(label,icon) {
  if (!document.body) return;
  const prev=document.getElementById('bne-arrival');
  if(prev) prev.remove();
  if(!label) return;
  const el=document.createElement('div');
  el.id='bne-arrival';
  el.style.cssText='pointer-events:none;position:fixed;top:6vh;left:50%;transform:translateX(-50%);display:flex;align-items:center;gap:13px;z-index:10000;background:rgba(15,24,33,.92);color:white;padding:10px 18px;border-radius:7px;box-shadow:0 4px 14px #0005;font:500 clamp(15px,1.25vw,22px) "Segoe UI",sans-serif;max-width:85vw;';
  if(icon){
    const img=document.createElement('img');
    img.style.cssText='width:45px;height:30px;object-fit:contain';
    img.src='data:image/png;base64,'+icon;
    el.appendChild(img);
  }
  el.appendChild(document.createTextNode('Welcome to '+label));
  document.body.appendChild(el);
  setTimeout(()=>el.remove(),5000);
  if(el.animate) el.animate([{opacity:0},{opacity:1,offset:.05},{opacity:1,offset:.91},{opacity:0}],5000);
})
]=]
-- Extend the stock night controller when Earth is loaded. It owns the
-- weather check, time steps, material reloads and mission reset.
local registered
local function windows()
  local lights = package.loaded['beamngEarth/nightlights']
  if not lights or lights == registered or not lights.MAPS or not lights.MATERIALS then return end
  local root = '/levels/beamng_earth/art/shapes/beamngEarth/'
  local profiles = read('windows')
  if not profiles then return end
  for name, profile in pairs(profiles) do
    local paths = {}
    for i, file in ipairs(profile.maps) do paths[i] = root .. file end
    lights.MATERIALS[name .. '_lit'] = { '1 1 1', profile.nits }
    lights.MAPS[name .. '_lit'] = paths
  end
  registered = lights
end

-- Darvaza. Earth owns the anchor. Re-resolve the coordinates after a rebase.
local fireIDs,fireX,fireY,fireZ={},nil,nil,nil
local function clearFire()
  for _,id in ipairs(fireIDs) do
    local obj=scenetree.findObjectById(id)
    if obj then obj:delete() end
  end
  fireIDs,fireX,fireY,fireZ={},nil,nil,nil
end

local function fireObject(kind,x,y,z,fields)
  local obj=createObject(kind)
  if not obj then return end
  obj.canSave=false
  for key,v in pairs(fields) do obj:setField(key,0,v) end
  obj:registerObject('')
  fireIDs[#fireIDs+1]=obj:getID()
  if scenetree.MissionGroup then scenetree.MissionGroup:addObject(obj) end
  obj:setPosRot(x,y,z,0,0,0,1)
  obj:postApply()
end

local function darvaza(api,pos)
  if not pos or not api.toGame or not api.groundHeight or
    ((pos.lat-40.252536)*111100)^2+((pos.lon-58.439604)*85100)^2>475^2 then
    if fireX then clearFire() end
    return
  end
  local x,y=api.toGame(40.252536,58.439604)
  if not x or not y then clearFire() return end
  local z=api.groundHeight(x,y)
  local rim=api.groundHeight(x+39,y)
  if not z or not rim or rim-z<9 then clearFire() return end
  if fireX and math.abs(x-fireX)+math.abs(y-fireY)+math.abs(z-fireZ)<.6 then return end
  clearFire()
  fireX,fireY,fireZ=x,y,z
  for j=0,18 do
    local a,r=j*2*math.pi/19,4+17*((j*7)%19)/19
    local u,v=x+r*math.cos(a),y+r*math.sin(a)
    local h=api.groundHeight(u,v)
    if h then
      fireObject('ParticleEmitterNode',u,v,h+.21,{
        dataBlock='lightExampleEmitterNodeData1',emitter=(j%4==0 and 'BNGP_29' or 'BNGP_27'),
        velocity='0.7',active='1'})
    end
  end
  for j=0,2 do
    local a=j*2*math.pi/3
    fireObject('PointLight',x+10*math.cos(a),y+10*math.sin(a),z+10,
      {color='1 0.26 0.035 1',radius='33',intensity='31000',castShadows='0',isEnabled='1'})
  end
end

local function update(dt)
  elapsed=elapsed+dt
  if elapsed<.65 then return end
  elapsed=0
  windows()
  local api=rawget(_G,'beamngEarth_api')
  local pos=api and api.ready() and api.pose()
  local ok=pcall(darvaza,api,pos)
  if not ok then clearFire() end
  if not pos then pending=nil; return end
  local r=lookup(pos.lon,pos.lat)
  if not r or (last and last[5]==r[5]) then pending=nil; return end
  if pending~=r[5] then pending=r[5]; return end
  countries=countries or read('countries')
  local cc=r[6]
  local country=not last or last[6]~=cc
  local label=country and countries[cc] or r[7]
  local icon=read('f'..(country and cc or r[8]))
  last,pending=r,nil
  if label and label~='' then
    be:executeJS(render..'('..jsonEncode(label)..','..jsonEncode(icon and icon.png or '')..');')
  end
end
function M.onUpdate(dtReal) update(dtReal) end
function M.onClientEndMission()
  clearFire()
  if last then be:executeJS(render.."('','');") end
  last,pending,cell,rows,cache=nil,nil,nil,nil,nil
end
M.onExtensionUnloaded=M.onClientEndMission
return M
