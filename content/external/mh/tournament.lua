-- Tournament of Seven Gates: an eight-fighter single elimination bracket.
-- The player contests three bouts; the other side of the bracket is decided by lot.
local ui = require('external.mh.ui')
local me = start.f_getCharData(start.p[1].t_selected[1].ref).char
me = me:match('([^/\\]+)%.def$') or me

local pool = {}
for _, k in ipairs({'kheper', 'asethara', 'ankhsekh', 'eryndor', 'vaelith', 'sethrak', 'kharzun', 'xilith',
	'nemesis', 'mordakai', 'seraphel', 'nekhar', 'vespera', 'aurek', 'varkhos'}) do
	if k ~= me:lower() then table.insert(pool, k) end
end
local bracket = {me}
while #bracket < 8 do
	table.insert(bracket, table.remove(pool, math.random(#pool)))
end

local names = {'FIRST ROUND', 'SEMIFINAL', 'FINAL'}
for r = 1, 3 do
	local body = ''
	for i = 1, #bracket, 2 do
		body = body .. bracket[i]:upper() .. '  VS  ' .. bracket[i + 1]:upper() .. '\n'
	end
	ui.read(names[r], body)
	setMatchNo(r)
	if not launchFight{p2char = {bracket[2]}, ai = 3 + r} then return end
	local nextRound = {bracket[1]}
	for i = 3, #bracket, 2 do
		table.insert(nextRound, bracket[i + math.random(0, 1)])
	end
	bracket = nextRound
end
ui.read('CHAMPION', 'The seventh gate opens. The prize offered is immortality. You have learned what the contest was making, and from what.')
setMatchNo(-1)
