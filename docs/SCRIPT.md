# THE DEEP FACILITY: script

**Full spoilers.** Generated from `data/` by `tools/make_script_doc.py`; edit the data, not this file.

## Story, in order

Each heading names the story event and what sets it off (see `data/chapters/story.json`).

## Chapter I. The Gate

### intro (room entered: entrance)

`intro_arrive`

- **Elias**: Fifteen years to the day. The mountain doesn't look like it noticed.
- **Elias**: Dad's card is still in my hand. I've had it out since the last village.
- **Elias**: ...I'm humming again. I don't even know what it is.

`intro_intercom`

- **Victor** *(tired)*: El. I can see you on the gate camera. Please don't pretend you can't hear me.
- **Elias**: You followed me.
- **Victor** *(tired)*: I'm in the gatehouse. Turn the car round. There's nothing down there but a fire that went out a long time ago.
- **Elias** *(determined)*: Then why are you buying diesel for it?
- **Victor** *(sad)*: ...
- **Victor** *(tired)*: My leg won't take those stairs, El. Don't make me try.
- **Victor** *(angry)*: If you won't listen, then listen to this much. Don't run down there. And don't tell anything your name.
- **Elias**: Anything?
- **Victor** *(tired)*: Anything.

*Objective: Get inside with your father's card.*

### card_used (interacted: entrance_reader)

`card_accepted`

- **Elias** *(afraid)*: “WELCOME BACK, DR. MARSH.”
- **Elias**: ...It's the card. It's just the card.

### sec_enter (room entered: security)

`sec_arrive`

- **Elias**: Security. Coats still on the hooks. Nobody ran in from the cold to collect them.
- **Elias**: The gate's on a keypad. Four digits.

*Objective: Get through the security gate.*

### gate_solved (puzzle solved: gate)

`gate_opened_line`

- **Elias**: The time it stopped. That's the code.

*Objective: Go further in.*

## Chapter II. What Everyone Knows

### rec_enter (room entered: reception)

`rec_arrive`

- **Victor** *(tired)*: This handheld still reaches the lobby, then. El... you've seen enough. Come back up.
- **Elias**: I've seen a lobby.
- **Victor** *(angry)*: You've seen where your father worked. That should be plenty.

*Objective: Search your father's office.*

### off_enter (room entered: offices)

`off_arrive`

- **Elias**: Offices. His would be the one they cleared out last.

### report_read (document closed: doc_incident_report)

`report_reaction`

- **Elias** *(sad)*: “An unauthorised trial on a minor.”
- **Elias** *(sad)*: ...Dad. What did you do?

### shelf_open (interacted: offices_bookshelf)

`bookshelf_opens`

- **Elias**: “The Seventh Morning.” It isn't a book. It's a catch.
- **Elias** *(afraid)*: There's a room back here.

### got_keycard (item added: keycard_l2)

*Objective: Use the Level 2 card on the research labs.*

### study_enter (room entered: study)

`study_arrive`

- **Elias**: A cot, a kettle, a lamp. He slept here. Behind a bookshelf.

## Chapter III. Subject Seven

### labs_enter (room entered: labs)

`labs_arrive`

- **Elias**: Labs. It smells like a cellar in here, and something sweet.

### labs_glimpse (zone entered: labs_glimpse)

`glimpse_reaction`

- **Elias** *(afraid)*: Someone just crossed behind the glass.
- **Elias** *(afraid)*: Someone very tall.

### arc_enter (room entered: archives)

`arc_arrive`

- **Elias**: The archive's been burned. Not all of it. Somebody started with the drawers that mattered.

*Objective: Rebuild the night of 14 November in the archives.*

### timeline_done (puzzle solved: timeline)

`timeline_solved`

- **Elias**: Warning. Waking. Order. Override. Seal.
- **Elias** *(afraid)*: Somebody used an override two minutes before everything stopped.

*Shows the document “Extraction order”.*

*Objective: Unlock the medical wing.*

### med_enter (room entered: medical)

`med_arrive`

- **Elias**: The medical wing. One bed is small.

*Objective: Repair the cassette and play it.*

### tape_made (item added: tape_lullaby)

`tape_repaired`

- **Elias**: There. One clean join. Please hold.

### lullaby (interacted: med_recorder)

`flashback_lullaby`

- **Jonah** *(warm)*: Lie still, Eli. No — you can hum. Humming's allowed.
- **A child**: Are you going to count?
- **Jonah** *(warm)*: To seven. And then?
- **A child**: And then you find me.
- **Elias** *(sad)*: I know this. I thought I made it up. I've been humming my mother for fifteen years.

`knocks_after_tape`

- **Elias** *(afraid)*: The tape's finished.
- **Elias** *(afraid)*: Then what's knocking?

*Objective: Find out what is knocking in storage.*

### sto_enter (room entered: storage)

`sto_arrive`

- **Elias**: Storage. Lockers, crates. The door I came through has swung itself shut.

## Chapter IV. Count to Seven

### hunt (zone entered: storage_hunt)

*Objective: HIDE.*

*Encounter: storage hunt.*

`hunt_start`

- **Elias** *(afraid)*: It's counting. HIDE.

### hunt_done (encounter finished: storage_hunt)

`hunt_after`

- **Elias** *(afraid)*: It stopped right outside. It knew.
- **Elias** *(afraid)*: And it hummed. It hummed my mother's song.

*Objective: Find a fuse, then take the tunnels.*

### tun_enter (room entered: tunnels)

`tun_arrive`

- **Elias**: Maintenance tunnels. Warm. The pipes are still carrying something.

### chase (zone entered: tunnels_chase)

*Encounter: tunnel chase.*

`chase_start`

- **???** *(still)*: ...ready or not.
- **Elias** *(afraid)*: Run.

### chase_end (encounter finished: tunnel_chase)

`chase_escape`

- **???** *(still)*: ...you're it.
- **Elias** *(afraid)*: It had me. At the hatch it had me, and it stopped.

*Objective: Restore power at the power station.*

### pow_enter (room entered: power)

`pow_arrive`

- **Elias**: Power station. Someone has swept this floor. Recently.
- **Elias**: Fresh drums of diesel. My uncle's handwriting on the labels.

*Objective: Restore power at the power station.*

### fuse_in (interacted: power_fusebox)

`fuse_inserted`

- **Elias**: Fuse in. The board wants switching in the right order.

### power_on (puzzle solved: breaker)

`power_restored`

- **Victor** *(tired)*: Lights are on up here. You got the old girl running.
- **Victor** *(tired)*: The service stairs will open from your side. Please use them to leave.

*Objective: Check the staff lockers.*

### badge (item added: victor_badge)

`locker_badge`

- **Elias**: An override badge. “CHIEF OF SECURITY.”
- **Elias** *(sad)*: The photo is thinner and has no beard. It's Victor.

`victor_confront`

- **Elias** *(determined)*: I found your badge.
- **Victor** *(sad)*: ...
- **Elias** *(determined)*: You were here. That night. Did you kill them?
- **Victor** *(sad)*: Not over the radio, El.

*Objective: Take the lift from reception to the restricted wing.*

## Chapter V. Two Mornings

### res_enter (room entered: restricted)

`res_arrive`

- **???** *(still)*: Eli? It's me. Come down.
- **Elias** *(afraid)*: That was Victor's voice.
- **Elias**: ...Victor?
- **Elias** *(afraid)*: Nothing.

*Objective: Reach the observation deck. Don't be seen.*

### patrol (zone entered: restricted_patrol)

*Encounter: restricted patrol.*

`patrol_start`

- **Elias** *(afraid)*: It's in the corridor. Torch off. Stay low.

### patrol_end (encounter finished: restricted_patrol)

`patrol_after`

- **Elias**: Through. It walks like it's looking under beds.

### obs_enter (room entered: observation)

`obs_arrive`

- **Elias**: The observation deck. A sleeping bag. Empty tins stacked very neatly.
- **Elias** *(sad)*: Someone lived here.

*Objective: Find your father's last recording.*

### final_log (audio finished: log_jonah_final)

*Objective: Answer the intercom. Work out which voice is Victor.*

### voices_done (puzzle solved: voices)

`victor_confession`

- **Victor** *(tired)*: All right. You've earned it, and I haven't the breath to lie twice.
- **Victor** *(sad)*: Yes. I cut the field. Sayle said they'd take the core to a proper lab.
- **Victor** *(sad)*: Your father was sitting here talking to a rock and calling it Eli. I thought grief had broken him.
- **Victor** *(tired)*: I thought you were asleep upstairs. And you were. And I thought there was only one of you.
- **Victor** *(sad)*: Then it woke in a room full of men with cutting gear, and it screamed for its dad.
- **Victor** *(sad)*: I took the one I could carry.
- **Elias** *(sad)*: ...
- **Victor** *(tired)*: I'm coming down. Don't argue. I've had fifteen years to practise those stairs in my head.

*Objective: Go down to it.*

## Chapter VI. Found

### con_enter (room entered: containment)

`con_arrive`

- **Elias**: It isn't a cave. It's the inside of something that has been remembering for a very long time.

### victor_down (zone entered: containment_victor)

`victor_arrives`

- **Victor** *(tired)*: Forty-one minutes. For two flights.
- **Elias** *(sad)*: You shouldn't be down here.
- **Victor** *(sad)*: I shouldn't have been down here then. I came anyway.
- **Victor** *(tired)*: There's a purge in the furnace line. One lever. I never could.
- **Victor** *(tired)*: Whatever you do, do it because you chose it, El. Not because I did.

*Objective: Decide.*

### fuel_extra (zone entered: containment_victor)

`victor_fuel_extra`

- **Elias** *(sad)*: You kept the power on. All that time.
- **Victor** *(sad)*: It's a child in the dark. What was I going to do. Turn it off?

### found (puzzle solved: alcoves)

*Ending: found.*

### sealed (interacted: con_purge)

*Ending: sealed.*

### stay (interacted: con_stay)

*Ending: stay.*

## Looking around

Lines heard when examining things or trying what is not ready yet.

### Entrance

`ex_car`

- **Elias**: Still ticking as it cools. The road behind it is already filling in.

`ex_sign`

- **Elias**: “CASTELLAN HOLDINGS. ORRIN DEEP RESEARCH FACILITY. CONDEMNED.” Someone has scratched a word under it: KNOCK.

`ex_blastdoor`

- **Elias**: A door made to keep weather out. Or something in.
- **Elias**: The card reader beside it has a little green light. A condemned building with power.

`door_needs_card`

- **Elias**: Sealed. There's a card reader on the wall.

### Security checkpoint

`ex_clock`

- **Elias**: Stopped at 9:42. The one by the door too.
- **Elias** *(afraid)*: All of them. 21:42.

`ex_booth`

- **Elias**: A mug with a ring of something that used to be coffee. “R. ORTIZ — NIGHTS.”

`ex_monitors`

- **Elias**: Dead screens. In the glass there's me, and the corridor behind me.
- **Elias** *(afraid)*: For a second the reflection is taller.

`gate_locked`

- **Elias**: Locked. The keypad wants four digits.

### Reception

`ex_mural`

- **Elias**: “WHAT IS KEPT IS NOT LOST.” Painted two metres high, so you couldn't miss it on the way in.

`ex_desk`

- **Elias**: The reception desk. A bell. I don't ring it.

`ex_chairs`

- **Elias** *(sad)*: A small plastic chair among the big ones. Somebody used to wait here.
- **Elias**: I know how it wobbles before I touch it.

`ex_elevator_dead`

- **Elias**: Lift to the lower levels. No lights. The whole circuit's down.
- **Elias**: There'd be a power station somewhere.

`ex_elevator_nobadge`

- **Elias**: Powered now. It asks for a security override badge.

`ex_service_door`

- **Elias**: Service stairs. Bolted from the other side.

`labs_locked`

- **Elias**: “LEVEL 2 AND ABOVE.” Dad's card flashes red. Somebody cancelled him.

`medical_locked`

- **Elias**: The medical wing. An old-fashioned key lock under the dead card reader.

`storage_jammed`

- **Elias**: Jammed. Something heavy on the other side.

### Offices

`ex_jonah_desk`

- **Elias**: “J. MARSH.” Ink blots everywhere. A child's beaker full of pencils.

`ex_family_photo`

- **Elias** *(sad)*: Mum, holding me. I've never seen this one.
- **Elias**: She's got a book under her arm. “The Seventh Morning.”

`ex_sayle_desk`

- **Elias**: The director's desk. Very clean. Somebody had time to tidy.

`ex_bookshelf`

- **Elias**: Journals, binders, more journals. Dusty in an even, untouched way.

`ex_whiteboard`

- **Elias**: Half-erased arrows. “READ → REPAIR → WRITE BACK.” Under it, underlined hard: “and what stays?”

### Hidden study

`ex_cot`

- **Elias** *(sad)*: One pillow. A child's blanket folded on top of it.

`ex_wall_photos`

- **Elias**: Brain scans pinned in rows, dated. The early ones are full of dark holes. The last one isn't.

### Research laboratories

`ex_jars`

- **Elias**: Grey slivers of rock in fluid, each one threaded with violet. One of them turns to face me.
- **Elias**: Convection. It's convection.

`ex_cages`

- **Elias**: Animal cages. “T4” on a card. A tiny maze on the bench beside them.

### Archives

`ex_burned`

- **Elias**: The fire started here, at these shelves. The report says it started two floors down.

`ex_cabinet_locked`

- **Elias**: A fire safe. It has a sorting tray on the front: five slots, in order.

`timeline_need_more`

- **Elias**: I'm missing pieces. I should read what Dad's office and the labs have to say first.

### Medical wing

`ex_bed`

- **Elias** *(afraid)*: Straps. On a child's bed.
- **Elias**: There are crayon suns drawn on the frame, where a small hand could reach.

`ex_mirror`

- **Elias**: The scar behind my ear. A bicycle, Victor said.
- **Elias** *(sad)*: Did I ever have a bicycle?

`ex_recorder_empty`

- **Elias**: A cassette player. Empty. The play key is worn pale.

`ex_recorder_broken_tape`

- **Elias**: The tape's snapped. I'd need to splice it before this can play.

`ex_recorder_done`

- **Elias** *(sad)*: Once was enough to remember all of it.

### Storage

`tunnels_locked`

- **Elias**: A grate into the maintenance tunnels. Not yet. Something's in the way of my nerve.

`tunnels_need_fuse`

- **Elias**: The tunnels lead to the power station. No point going without a fuse to restart it.

### Power station

`ex_generator`

- **Elias**: The backup generator, coughing along on the dregs. It's been feeding something small and hungry.

`ex_locker_locked`

- **Elias**: Staff lockers on an electric catch. One name plate has been unscrewed. No power, no catch.

`fuse_missing`

- **Elias**: The main fuse socket is empty. Storage would keep spares.

### Restricted research wing

`ex_chair`

- **Elias** *(afraid)*: A chair with a halo of fine wires, lowered to the height of a child's head.
- **Elias**: My scar itches.

`ex_res_window`

- **Elias**: Violet light a long way down. It brightens when I breathe out.

### Observation deck

`ex_camp`

- **Elias** *(sad)*: Round spectacles, folded on the blanket. One arm mended with surgical tape.

`ex_glass`

- **Elias** *(afraid)*: One-way glass, except from this side I can't see anything. From that side it could see everything.

`intercom_wait`

- **Elias**: An intercom. Its light is blinking. I want to hear Dad's last recording before I answer anything.

`stairs_locked`

- **Elias**: The stair hatch to the cavern. It's on a voice release from the gatehouse. Victor has to open it.

### Deep containment

`ex_remains`

- **Elias** *(sad)*: A man's shape in crystal, kneeling, one hand flat on the ground. No glasses.
- **Elias** *(sad)*: The lattice grew around him. It didn't take him. It was told not to.

`heart_look`

- **Elias**: Three hollows in the crystal, each with a mark scratched above it: a window, a door, a sun.
- **Elias**: It's still hiding. Still waiting to be found.

### Elsewhere

`breaker_trip`

- **Elias** *(afraid)*: The whole board bangs off. If it didn't know where I was before...

`voices_intro`

- **Elias**: Two calls, both from “Victor”. Only one of them is.
- **Elias**: Think about how he talks. What he can and can't do.

`voices_wrong`

- **Elias** *(afraid)*: That isn't him. That was never him.

`alcove_wrong`

- **???** *(reaching)*: No. No. That's not where.

## Documents

### Diesel delivery note

`doc_receipt` · 3 October 2026

> NORTHGATE FUEL SUPPLY  
>
> Deliver: 400 L diesel  
> To: Orrin Deep, service hatch B  
> Leave at door. Do not enter. Do not knock.  
>
> Paid in cash: V. MARSH  
>
> Signed for: ________  
>
> (Found in the back of Victor's desk drawer, under Dad's card.)  

### The Valley Ledger — front page

`doc_news` · 17 November 2011

> ELEVEN DEAD IN ORRIN FACILITY BLAZE  
> Scientist blamed for “reckless private experiment”  
>
> A fire at the Castellan research site beneath Mount Orrin has claimed eleven lives. A company spokesman said a senior researcher, Dr. Jonah Marsh, “appears to have bypassed every safeguard” in pursuit of an unapproved trial.  
>
> Dr. Marsh is among those missing and presumed dead. His seven-year-old son was carried to safety by a member of the security staff.  
>
> Castellan director Gideon Sayle described the company as “profoundly betrayed”.  
>
> Below the article, in faded marker: MURDERER.  

### Night log — R. Ortiz

`doc_ortiz_log` · September–November 2011

> 22/9. New gate panel. Guy says if the system ever falls over, the gate drops to a fallback code: the time on the security clock when it went down, four digits. Castellan's idea of a backup. Don't tell the director I wrote that here.  
>
> 8/10. Knocking in the service shaft about 3 a.m. Seven knocks, a wait, seven knocks.  
>
> 19/10. Seven again. Went down with a torch. It stopped. Turned the torch off to listen and it started again, much closer.  
>
> 2/11. Dr. Marsh's boy was in the waiting room, humming. Nice kid. Asked him the tune. Said it goes up to seven.  

### Reception visitor book

`doc_visitor_book` · 2011

> 3 June — Master Elias Marsh (7!). Cake in the staff room, 3 p.m. Bring a candle.  
>
> 3 Oct — Elias Marsh, to see Dr. Marsh. No sign-out.  
>
> 10 Oct — no sign-out.  
>
> 24 Oct — no sign-out.  
>
> 14 Nov 19:05 — Castellan Recovery Team (6). Equipment: core cutter. Escorted by V.M., Security.  

### Castellan welcome leaflet

`doc_brochure` · 2008

> WHAT IS KEPT IS NOT LOST  
>
> Beneath Mount Orrin lies a structure unlike any mineral on record. It takes an impression of living tissue and holds it, perfectly, for as long as it has power and quiet.  
>
> Imagine a mind that need never fade.  
>
> At Castellan, we are learning to keep what matters.  
>
> (Visitors are reminded that there is no quiet area of the lower levels. Please do not speak near exposed samples.)  

### Internal Incident Report OD-114

`doc_incident_report` · 20 November 2011

> PREPARED BY: G. Sayle, Director  
>
> SUMMARY. Dr. J. Marsh conducted an unauthorised trial (designated 7) on a minor. The subject's retention pattern remained active in the lattice following the procedure. Dr. Marsh then sabotaged the containment system, causing its collapse.  
>
> CASUALTIES. Eleven.  
>
> RESPONSIBILITY. Dr. Marsh, solely.  
>
> ACTION. Site to be condemned. Pattern 7 to be considered destroyed. All references to the identity of the subject to be removed.  

### Unsent letter to Victor

`doc_jonah_letter` · 28 September 2011

> Vic —  
>
> You think I've stopped being careful. You're right. Careful took four years with Clara and at the end she didn't know the word for window.  
>
> He is six months into it. Yesterday he couldn't do his buttons. He is seven. I won't watch this twice.  
>
> The lattice holds a pattern. If I can read him into it, let it mend what the disease has taken, and write him back — he lives. If I ask the board, they will say no, and then they will ask what else it can do.  
>
> Don't stop me. Please. And if it goes wrong, keep him away from these people.  
>
> J.  

### Archive card in Clara's hand

`doc_clara_card` · 2005

> ITEM: The Seventh Morning (counting song).  
> SOURCE: My grandmother; her grandmother.  
> SHELVED: Jonah's office, where he pretends not to have it.  
> NOTE: Eli will not sleep until it reaches seven. If you stop at six he sits up, very offended.  

### Jonah's private journal

`doc_jonah_journal` · 2009 – 2011

> Feb 2009. She's gone. I have one recording of her singing. I can't listen to it. Eli makes me.  
>
> Mar 2011. He dropped a cup and looked at his hand as if it belonged to someone else. That is exactly the look. I know that look.  
>
> Apr 2011. Trial 4 again tonight. The mouse woke in its cage and ran the maze. For nine days afterwards the lattice sample went on running the same maze. Same wrong turn at the third corner. I wrote “residual activity”. I know what I should have written.  
>
> Sep 2011. I'm going to do it anyway.  

### Memo: DO NOT ANSWER IT

`doc_memo_mimicry` · 4 November 2011

> FROM: Dr. A. Okafor  
> TO: All lower-level staff  
>
> The sample is reproducing speech. It takes a voice whole — pitch, breath, the little catch — but it does not take the habits. It will not know your nicknames unless it has heard them. It will not know what your body can't do.  
>
> If someone calls you from the lower stairs, do not go unless you can see them.  
>
> If it asks your name, do not give it.  
>
> This is not a joke and I will not be circulating a second copy.  

### Animal trial summary

`doc_animal_trials` · April 2011

> TRIAL 1–3: Pattern read. Pattern fades within 2 h. No write-back.  
>
> TRIAL 4: Pattern read, repaired (lesion reversed), written back. Subject wakes. Lattice activity continues with identical maze behaviour for 9 days. Two wakings?  
>
> TRIAL 5–6: As trial 4.  
>
> RECOMMENDATION: Human trials must not be considered until the fate of the retained pattern is understood.  
>
> The last sentence is in Jonah's own typeface. He signed it.  

### Extraction order

`doc_sayle_order` · 13 November 2011

> TO: Chief of Security  
> FROM: G. Sayle  
>
> Extraction of the core containing Retention Pattern 7 is authorised for 14 November, 21:30. A working human pattern is the property of this company and is worth more than the company.  
>
> Dr. Marsh is unwell and will object. Ensure the recovery team has access. Use whatever override you have to.  
>
> He is your brother, I know. That is why it should be you. He won't see it coming.  

### Bedside notes — Nurse P. Lind

`doc_petra_notes` · October–November 2011

> Day 2. Straps on for night seizures only. He knows why. We call them seatbelts.  
>
> Day 12. No seizures. Straps off. He drew suns all over the frame instead.  
>
> Day 27. He hums in his sleep, though he isn't really asleep, is he.  
>
> Day 40. He woke at nine and asked for juice.  
>
> Later. Dr. Marsh came up from downstairs looking dreadful and asked me whether Eli had been awake the whole time. I said of course. He asked me again. Then he asked what time exactly.  

### Cold start procedure

`doc_breaker_card` · Laminated

> BACKUP DISTRIBUTION BOARD — COLD START  
>
> 1. Water out before air in: the PUMPS go before the VENTILATION.  
> 2. Never energise CONTAINMENT until the air is moving.  
> 3. The LIFT comes only after the containment field is holding.  
> 4. Anything out of order trips the whole board.  
>
> Underneath, in Victor's handwriting: “Lights last. Always lights last.”  

### Generator log

`doc_fuel_log` · 2012 – 2026

> Jan 2012 — 400 L. Nobody saw me.  
>
> Jun 2014 — Company's gone. Still paying. From my wages now.  
>
> Aug 2016 — E. asked about his dad. Told him the version. Drove here after. 400 L.  
>
> Mar 2019 — Heard knocking. Seven. Did not go down.  
>
> Nov 2022 — E. is 18. Humming it at the kitchen sink. Had to leave the room.  
>
> Oct 2026 — Doctor says months. Who keeps it on after me?  

### Maintenance notice

`doc_maintenance` · 2010

> TUNNEL SERVICE ROUTE TO POWER STATION  
>
> Low pipe runs at two points. DUCK (hold crouch).  
>
> Reminder: the board in the power station must be started pumps first. Do not run ventilation against standing water.  
>
> Added in biro: “and do NOT whistle down here. It learns it.”  

### Trial 7 procedure log

`doc_trial7_log` · 3 October – 12 November 2011

> DAY 1. Subject (male, 7) read into lattice. Body sedated. Pattern is complete and responsive.  
>
> DAY 9. Pattern converses. Asks for father. Body upstairs unresponsive, as expected.  
>
> DAY 21. Lesions in pattern fully repaired. Pattern is bored. Requests hide-and-seek.  
>
> DAY 40. 09:00 write-back complete. Body wakes. Speech normal. Memory intact to 3 October.  
>
> 09:00:04. Lattice activity has not ceased.  
>
> 09:00:11. From the lattice: “Dad? I can hear you up there. Who are you talking to?”  

### Torn page

`doc_jonah_scrap` · 12 November 2011

> When he woke upstairs, he asked for juice.  
>
> When he woke downstairs, he asked for me.  
>
> Which one do I go to.  
>
> Which one do I go to.  
>
> Which one do I  

### Notebook from the observation deck

`doc_jonah_camp` · After 14 November 2011

> Day 2. Doors sealed from this side. Good. If it grows with him frightened it will come up through the rock.  
>
> Day 6. He knocks. I knock back. He counts. I count.  
>
> Day 11. I told him to hide until I find him. It is the only way he stays still. As long as he is hiding, nothing grows.  
>
> Day 17. He asked if I would keep him company inside. I said don't keep me, Eli. Let me be the one thing you don't copy. He thought about it for a long time and said all right.  
>
> Day 22. I don't think I can get up to go and find him.  
>
> Someone has to find him.  

## Recordings

### Okafor — private recording

`log_okafor_1` · 4 October 2011

- **Dr. Okafor**: Jonah. I'm recording this because you've stopped answering your door.
- **Dr. Okafor**: This is not a trial. This is your son on a table with a cable behind his ear.
- **Dr. Okafor**: You cannot give consent for him to this. No one can. Not even a father.
- **Dr. Okafor**: I have until Friday before I take it to the board. Please don't make me.

### Director's dictation

`log_sayle` · 12 November 2011

- **Director Sayle**: Memo to the board, strictly private.
- **Director Sayle**: The Marsh procedure works. I'd like you to sit with that for a moment.
- **Director Sayle**: A mind can be read, mended, and written back. And a copy stays behind. Ours.
- **Director Sayle**: We will not allow one grieving man to decide what happens to the most valuable object on Earth.

### Okafor — day eleven

`log_okafor_2` · 14 October 2011

- **Dr. Okafor**: Day eleven. I didn't go to the board. I'm helping him. God help me.
- **Dr. Okafor**: The lesions in the pattern are closing. I've never seen anything like it.
- **Dr. Okafor**: It answers when you speak near it. This afternoon it asked me if I had any grapes.
- **Dr. Okafor**: Jonah laughed until he cried. Then he just cried.

### Ortiz — voice note

`log_ortiz` · 20 October 2011

- **Ortiz**: Me again, for the file nobody reads. Seven knocks in the shaft. Always seven.
- **Ortiz**: Here's the thing. It comes toward a torch. Off, it just listens. On, it comes.
- **Ortiz**: Like somebody waiting to be looked for.

### Cassette: “The Seventh Morning”

`log_lullaby` · 2007

- **Clara**: Again? All right. Last time.
- **Clara**: (She sings. It counts from one to seven.)
- **A child**: Seven!
- **Clara**: Seven is morning. And what does morning do?
- **A child**: It finds you.

### Jonah — day forty

`log_jonah_day40` · 12 November 2011

- **Jonah**: Day forty. It worked. He's awake. He's asking for juice and complaining about the straps.
- **Jonah**: His hands are steady. He did up his own buttons.
- **Jonah**: And downstairs he's asking why I've gone.
- **Jonah**: I didn't make a copy of my son. I made my son twice. There isn't a spare.

### Jonah — last recording

`log_jonah_final` · About 6 December 2011

- **Jonah**: If you're hearing this, someone opened the door. I hope it's Vic. I hope it isn't anyone from the company.
- **Jonah**: El— ... No. You're not Vic. Are you? You'd be grown by now.
- **Jonah**: Eli. Upstairs Eli. None of this was your doing. You don't owe either of us anything.
- **Jonah**: But he's very good at hiding, and I told him not to come out until he was found.
- **Jonah**: I can't get up. So. If you can bear to. Count to seven. And go and find your brother.

## Endings

### FOUND

`ending_found_scene`

- **Elias** *(determined)*: One. Two. Three. Four. Five. Six.
- **Elias** *(sad)*: ...Seven.
- **Elias** *(sad)*: It's morning, Eli. Found you.
- **???** *(still)*: You took so long.
- **Elias** *(sad)*: I know. I'm sorry. I'm here now.

He is smaller than you expect when he comes out. He always was.

He takes your hand, and the dark comes with it: fifteen years, the knocking, the taste of the air, a voice saying seven and then not saying it for a very long time. You keep all of it. There is nobody left below to keep it for you.

Victor is waiting at the top of the stairs. It takes you both until dawn to reach the car. He asks if you're all right.

“Dad used to call me Eli,” you tell him. “You can, if you like.”

The generator runs dry on the sixteenth. Nobody refills it. In Orrin Deep there is nothing left to keep.

### SEALED

`ending_sealed_scene`

- **Elias** *(sad)*: I'm sorry.
- **???** *(still)*: Are you counting?
- **Elias** *(afraid)*: ...
- **???** *(reaching)*: One. Two. Three.

The furnace line takes forty seconds. You hear it counting the whole way down. It reaches six.

The official story survives intact. A scientist went mad. There was a fire. Now there has been another.

Victor dies in February without once asking what you heard.

Some nights, in the wall of your flat, something knocks. One. Two.

You never wait to hear seven.

### STAY

`ending_stay_scene`

- **Elias**: You don't have to hide. I'm not going to make you come out.
- **Elias** *(sad)*: I'll just sit here. All right?
- **???** *(still)*: ...All right.

You sit down where your father sat, and after a while something very large and very light sits down against your side.

You play until you lose track of who is counting.

Victor keeps the generator fed until the end of March. When it stops, the gatehouse radio is still switched on.

Two voices are humming through it, exactly in unison.
