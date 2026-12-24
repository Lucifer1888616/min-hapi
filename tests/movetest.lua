-- Test harness, run once per tick via [Common] Lua.  Never shipped.
-- Forces each move of P1 against a passive P2 and records what happened.
if not MT then
	MT = {i = 0, t = 0, results = {}}
	local f = io.open('save/movetest_plan.txt', 'r')
	MT.plan = {}
	for line in f:lines() do
		local name, state, gap, mode = line:match('^(%S+) (%d+) (%d+) (%S+)$')
		if name then table.insert(MT.plan, {name = name, state = tonumber(state), gap = tonumber(gap), mode = mode}) end
	end
	f:close()
end

if roundState() ~= 2 then return end

local function sc(pn, code)
	if player(pn) then runStateController(id(), code) end
end

local m = MT.plan[MT.i]
if m == nil or MT.t > 260 then
	if m then
		player(1)
		local p1state, p1life, p1x = stateNo(), life(), posX()
		player(2)
		table.insert(MT.results, string.format('%s dmg=%d healed=%d endstate=%d p2state=%d crossed=%d',
			m.name, m.life2 - (MT.min2 or m.life2), MT.healed, p1state, stateNo(), MT.crossed))
		local f = io.open('save/movetest_result.txt', 'w')
		f:write(table.concat(MT.results, '\n') .. '\n')
		f:close()
	end
	MT.i = MT.i + 1
	MT.t = 0
	if MT.plan[MT.i] == nil then os.exit() end
	return
end

MT.t = MT.t + 1
if MT.t == 1 then
	for pn = 1, 2 do
		if player(pn) then
			selfState(0)
			setLife(pn == 1 and 500 or lifeMax())
			sc(pn, 'VelSet{x: 0; y: 0}')
			sc(pn, 'PosSet{x: ' .. (pn == 1 and -m.gap / 2 or m.gap / 2) .. '; y: 0; z: 0}')
			sc(pn, 'VarSet{v: 6; value: 0}')
		end
	end
elseif MT.t == 40 then
	-- re-centre after any camera drift, then act
	sc(1, 'PosSet{x: ' .. -m.gap / 2 .. '; y: 0}')
	sc(2, 'PosSet{x: ' .. m.gap / 2 .. '; y: 0}')
	sc(1, 'VarSet{v: 7; value: ' .. (m.mode == 'mercy' and 1 or 0) .. '}')
	player(2)
	m.life2 = life()
	MT.min2 = m.life2
	MT.healed, MT.crossed = 0, 0
	player(1)
	MT.start1 = life()
	changeState(m.state)
elseif MT.t == 41 and m.mode == 'counter' then
	-- the dummy attacks into the counter
	player(2)
	changeState(210)
elseif MT.t > 40 then
	player(1)
	local x1 = posX()
	MT.healed = math.max(MT.healed, life() - MT.start1)
	player(2)
	MT.min2 = math.min(MT.min2, life())
	if x1 > posX() + 5 then MT.crossed = 1 end
end
