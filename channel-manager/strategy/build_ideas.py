import json, sys
ev = {json.loads(l)['id']: json.loads(l) for l in open('evidence.jsonl', encoding='utf-8')}
# id, title, pillar, angle, type
I = [
("saladin-three-stories","Saladin: Hero, Holy Warrior or Usurper? (1187)","Rulers & Rivals","One man, three sets of chroniclers: Latin, Arab court, Mosul rival. Already scripted and narrated.","long-form documentary (ready)"),
("merer-diary-great-pyramid","The 4,500-Year-Old Diary of a Great Pyramid Worker","Evidence That Survived","The Wadi al-Jarf papyri: an inspector named Merer logs stone shipments for Khufu's pyramid.","long-form documentary"),
("sneferu-failed-pyramids","Sneferu: The Pharaoh Who Built 3 Pyramids to Get 1 Right","Rise of the Pharaohs","Meidum collapse, the Bent Pyramid's angle change, the Red Pyramid. Engineering by trial and error.","long-form documentary"),
("djoser-imhotep-first-pyramid","Imhotep: The Man Who Invented the Pyramid (2670 BC)","Rise of the Pharaohs","Direct sequel to Narmer: from mud-brick mastaba to stacked stone. Imhotep the architect who became a god.","long-form documentary"),
("ea-nasir-complaint","Ea-nasir: The Worst Merchant in History (1750 BC)","Evidence That Survived","The world's oldest customer complaint tablet and what Ur's copper trade looked like.","mid-length + 2 Shorts"),
("tomb-robbery-trials","The Tomb Robbery Trials of 1110 BC","Evidence That Survived","Court papyri record thieves, bribed officials and a mayor feud in Thebes. A real ancient crime story.","long-form documentary"),
("kushite-pharaohs-piye","The Black Pharaohs: When Kush Conquered Egypt","Lost Kingdoms","Piye marches north in 747 BC; Nubian kings rule Egypt as the 25th Dynasty.","long-form documentary"),
("old-kingdom-collapse-drought","2200 BC: The Drought That Broke the Pyramid Age","Collapses & Turning Points","End of the Old Kingdom, Pepi II's long reign and the 4.2-kiloyear climate event; what the evidence can and cannot show.","long-form documentary"),
("hatshepsut-erased","Hatshepsut: The Pharaoh Someone Tried to Erase","Rulers & Rivals","Who smashed her statues, when, and why it was probably not simple revenge.","long-form documentary"),
("kadesh-both-sides-won","Kadesh, 1274 BC: The Battle Both Sides Claimed They Won","Collapses & Turning Points","Ramesses II's propaganda versus Hittite records, ending in the first surviving peace treaty.","long-form documentary"),
("sargon-of-akkad","Sargon of Akkad: The Cupbearer Who Built the First Empire","Rulers & Rivals","Legend versus inscriptions; how one king united Sumer.","long-form documentary"),
("enheduanna-first-author","Enheduanna: The First Named Author Was a Princess","Rulers & Rivals","Sargon's daughter, high priestess at Ur, exiled and restored. Her hymns survive.","mid-length documentary"),
("ashurbanipal-library","The Library of Ashurbanipal: How Fire Saved 30,000 Tablets","Evidence That Survived","The burning of Nineveh baked the clay library hard; rediscovery in 1849 and the Flood tablet.","long-form documentary"),
("fall-of-nineveh-612","612 BC: The Fall of Nineveh and the End of Assyria","Collapses & Turning Points","How the ancient world's most feared empire collapsed in 15 years.","long-form documentary"),
("mitanni-forgotten-superpower","Mitanni: The Superpower History Forgot","Lost Kingdoms","Horse-chariot kingdom that married into Egypt's royal family, then vanished; capital still not found.","long-form documentary"),
("amarna-letters-diplomacy","The Amarna Letters: Kings Complaining to Pharaoh","Evidence That Survived","382 tablets of royal gossip, gold demands and vassal panic, read like a group chat of the Bronze Age.","long-form documentary"),
("akhenaten-abolished-gods","Akhenaten: The Pharaoh Who Abolished Egypt's Gods","Rulers & Rivals","A city built in five years and abandoned soon after; why the experiment failed.","long-form documentary"),
("hyksos-rule-egypt","The Hyksos: The Foreigners Who Ruled Egypt","Lost Kingdoms","Who they really were (Avaris DNA and strontium studies), and how Ahmose expelled them.","long-form documentary"),
("sea-peoples-1177","1177 BC: Who Were the Sea Peoples?","Collapses & Turning Points","The Medinet Habu reliefs, Ugarit's last letters and the systems-collapse view.","flagship long-form (30+ min)"),
("troy-wilusa-hittite-letters","Was Troy Real? The Hittite Letters About 'Wilusa'","Evidence That Survived","Hittite archive texts, Alaksandu of Wilusa, and what Hisarlik shows.","long-form documentary"),
("hittites-rediscovered","The Hittites: The Empire Rediscovered in 1906","Lost Kingdoms","An empire known only from the Bible until Hattusa's archive was dug up and read.","long-form documentary"),
("gilgamesh-real-king","Was Gilgamesh a Real King?","Rulers & Rivals","Sumerian King List, the walls of Uruk, and how a ruler became a legend.","mid-length documentary"),
("hammurabi-daily-life","What Hammurabi's Laws Reveal About Daily Life in Babylon","Evidence That Survived","Use the laws as a window on surgeons, builders, tavern-keepers and divorce.","long-form documentary"),
("elam-forgotten-rival","Elam: Mesopotamia's Forgotten Rival","Lost Kingdoms","The kingdom that stole the Hammurabi stele and was wiped out by Ashurbanipal.","long-form documentary"),
("minoans-thera-eruption","Did a Volcano End the Minoans?","Collapses & Turning Points","Thera's eruption, the tsunami debate and the Mycenaean takeover.","long-form documentary"),
("cyrus-cylinder-propaganda","Cyrus the Great: Liberator or Master of Propaganda?","Rulers & Rivals","The Cyrus Cylinder versus what Babylon's own chronicles say.","long-form documentary"),
("nebuchadnezzar-babylon","Nebuchadnezzar II: The King Who Rebuilt Babylon","Rulers & Rivals","Ishtar Gate, the Hanging Gardens question, and the siege of Jerusalem from Babylon's side.","long-form documentary"),
("aksum-african-empire","Aksum: The African Empire That Minted Its Own Gold","Lost Kingdoms","Obelisks, Red Sea trade and one of the first states to adopt Christianity.","long-form documentary"),
("pyramid-workers-town","Who Really Built the Pyramids? The Lost City of Workers","Rise of the Pharaohs","Heit el-Ghurab bakeries, workers' tombs, medical care: not slaves.","long-form documentary"),
("narmer-palette-short","The Narmer Palette in 60 Seconds","Evidence That Survived","Cut-down of the existing Narmer episode, linking back to it.","Short (from existing video)"),
]
ideas=[]
for i,(vid,t,p,a,ct) in enumerate(I,1):
    e=ev[vid]; med=e['median_top10']; top=e['top'][0]['views']
    if med < 5000 and top < 300000: comp="gap: few relevant videos found"
    elif med < 5000: comp="gap with proof of interest: one strong video, little else"
    elif med < 200000: comp="moderate competition"
    else: comp="crowded: proven demand, big channels present"
    ideas.append(dict(id=vid,rank=i,working_title=t,title_chars=len(t),pillar=p,angle=a,content_type=ct,
      evidence_status="observed: YouTube search snapshot (visible views of top-10 results); demand not measured",
      search_query=e['query'],observed_on="2026-12-05",competition_read=comp,
      search_top10_median_views=med,top_competitors=e['top'],
      source_urls=[x['url'] for x in e['top']],
      feasibility="fits existing tales-of-history-producer pipeline (script, Kokoro VO, code-drawn visuals)" if vid!="saladin-three-stories" else "already scripted, narrated, captioned (.srt) and rendered; needs packaging and upload",
      priority_rationale="", open_questions=[],
      selected=True, selection_basis="delegated: user asked the assistant to 'give me first 30 topics to start with'"))
json.dump(dict(focus="Tales of History: cinematic animated ancient-history documentaries (faceless, Kokoro narration)",
  audience="English-speaking adults curious about ancient civilizations; history-doc binge watchers",
  research_inputs=["tales-of-history/collected.json (368 videos, 13 competitor channels, observed 2026-12-05)","tales-of-history/evidence.jsonl (search snapshot per topic)"],
  note="search_top10_median_views is a visible-views snapshot, not search volume. Treat competition_read as a heuristic.",
  ideas=ideas), open('validated_ideas.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)
print(len(ideas)); [print(x['rank'],x['title_chars'],x['competition_read'][:12],x['working_title']) for x in ideas]
