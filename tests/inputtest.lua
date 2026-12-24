if roundState() ~= 2 then return end
IN = IN or {t = 0, seen = {}}
if roundNo() == 1 then if player(2) then setLife(0) end return end
IN.t = IN.t + 1
if IN.t == 2 then
  for pn = 1, 2 do if player(pn) then runStateController(id(), 'PosSet{x: ' .. (pn == 1 and -30 or 30) .. '}') end end
  player(2); setLife(200)
  io.open('save/ready', 'w'):close()
end
player(1); local s = stateNo()
if not IN.seen[s] then
  IN.seen[s] = true
  local f = io.open('save/states.txt', 'a'); f:write(s .. ' '); f:close()
end
