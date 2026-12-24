local story = require('external.mh.story')
story.run{
	hero = 'aurek', threshold = 2, unlocks = 'zelkara',
	chapters = {
		{title = 'THE REPEATED DAWN', foe = 'mordakai', stage = 'desert', ai = 2,
		 text = 'Aurek has counted the same sunrise for forty days. A monk in the desert asks what he means to do with the knowledge.'},
		{title = 'THE DEAD ROAD', foe = 'nekhar', stage = 'necropolis', ai = 3,
		 text = 'The only unwatched road to the Tribunal runs under the dead.',
		 choice = {prompt = 'NEKHAR BARS THE WAY', mercy = 'CARRY THE NAMES OF HIS DEAD', force = 'TAKE HIS LAMP'}},
		{title = 'THE MACHINE', foe = 'nemesis', stage = 'simulation', ai = 4,
		 text = 'NEMESIS-09 was sent to erase the movement. It asks whether a soldier may change its mind.',
		 choice = {prompt = 'THE MACHINE HESITATES', mercy = 'LET IT CHOOSE', force = 'REWRITE ITS ORDERS'}},
		{title = 'DOMINION', foe = 'zelkara', stage = 'tribunal', ai = 5,
		 text = 'Zelkara offers Aurek a seat. Every revolution has been offered one.',
		 choice = {prompt = 'THE SEAT IS EMPTY', mercy = 'BREAK IT UP FOR FIREWOOD', force = 'SIT, AND RULE BETTER'}},
	},
	liberation = {title = 'NO MORE THRONES', text = 'The assembly that follows is loud, slow and argumentative. Nobody can remember anything like it, which is the point.'},
	dominion = {title = 'THE GOOD GOVERNOR', text = 'Aurek rules well for a year, tolerably for ten. On the eleventh a young person counts the same sunrise twice.'},
}
