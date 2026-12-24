-- Boss Challenge: the seven Archons and then the Architect, one bout each.
local order = {'varkhos', 'nephrax', 'khemur', 'sathrion', 'morveth', 'zelkara', 'thamuz', 'aionnull'}
for i = matchNo(), #order do
	setMatchNo(i)
	if not launchFight{p2char = {order[i]}, ai = math.min(8, 3 + i)} then return end
end
mh.on_clear('bossrush')
setMatchNo(-1)
