-- Story campaign runner.  A chapter is narration, one bout, and sometimes a choice.
local ui = require('external.mh.ui')
local story = {}

function story.run(def)
	local karma = 0
	for i, c in ipairs(def.chapters) do
		ui.read(c.title, c.text)
		setMatchNo(i)
		if not launchFight{p1char = {def.hero}, p2char = {c.foe}, stage = 'stages/' .. c.stage .. '.def', ai = c.ai} then
			return
		end
		if c.choice then
			local pick
			repeat
				pick = ui.list(c.choice.prompt, {c.choice.mercy, c.choice.force}, 'CHOOSE: A/ENTER')
			until pick
			if pick == 1 then karma = karma + 1 end
		end
	end
	local ending = karma >= def.threshold and def.liberation or def.dominion
	mh.data.endings = mh.data.endings or {}
	mh.data.endings[def.hero] = true
	mh.data.unlocked[def.unlocks] = true
	mh.save()
	ui.read(ending.title, ending.text)
	setMatchNo(-1)
end

return story
