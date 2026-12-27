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

local function update(dt)
  elapsed=elapsed+dt
  if elapsed<.65 then return end
  elapsed=0
  windows()
  local api=rawget(_G,'beamngEarth_api')
  local pos=api and api.ready() and api.pose()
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
  if last then be:executeJS(render.."('','');") end
  last,pending,cell,rows,cache=nil,nil,nil,nil,nil
end
M.onExtensionUnloaded=M.onClientEndMission
return M
