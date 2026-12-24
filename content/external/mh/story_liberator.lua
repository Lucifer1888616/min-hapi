local story = require('external.mh.story')
story.run{
	hero = 'minhapi', threshold = 2, unlocks = 'minhapi',
	chapters = {
		{title = 'THE DESCENT', foe = 'kheper', stage = 'temple', ai = 2,
		 text = 'Min-Hapi arrives in the temple that already bears her image. Its captain, Kheper-Ra, will not let a stranger claim that face. "Prove you are not another projection," he says. She answers that she cannot, and that neither can he.'},
		{title = 'THE SPRING', foe = 'asethara', stage = 'waters', ai = 3,
		 text = 'Asethara guards the one water that does not erase. She has seen too many saviours to welcome another.',
		 choice = {prompt = 'THE ARCHIVE IS FAILING', mercy = 'TEACH HER TO REFILL IT HERSELF', force = 'BIND THE SPRING TO YOUR NAME'}},
		{title = 'THE DEFECTOR', foe = 'xilith', stage = 'mantid', ai = 4,
		 text = 'Among the growing vessels an Architect waits to learn whether what it built can be forgiven.',
		 choice = {prompt = 'XILITH ASKS TO BE JUDGED', mercy = 'REFUSE TO JUDGE: ASK IT TO REPAIR', force = 'PRONOUNCE SENTENCE'}},
		{title = 'WRATH', foe = 'varkhos', stage = 'furnace', ai = 5,
		 text = 'The first Archon feeds the furnace with every blow struck in anger. He invites you to be angry.',
		 choice = {prompt = 'VARKHOS HAS FALLEN', mercy = 'END THE WAR, SPARE THE WARRIOR', force = 'ANNIHILATE HIM'}},
		{title = 'THE ARCHITECT', foe = 'aionnull', stage = 'throne', ai = 6,
		 text = '"I am the first and the continuing," says AION-NULL. Min-Hapi asks when it was assembled.'},
	},
	liberation = {title = 'THE UNBOUND SHORE', text = 'Min-Hapi shows the Architect the conditions of its own arising. It is not destroyed. It is relieved of an impossible task. The Gates stand open and no one is commanded to pass through them.'},
	dominion = {title = 'THE EIGHTH THRONE', text = 'The Architect falls, and every eye turns to the one who felled it. Someone builds an altar. She has not yet refused it. The wheel, patient, begins to turn around her.'},
}
