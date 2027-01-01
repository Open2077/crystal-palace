# Crystal Palace sector map (r44)

Every area of the palace has a short sector id. The id shows up in three places:

- the **server log** (`[crystal_palace] sector: player 3 L2 -> L1 Arrivals hall ...`, plus the `where:` line every minute),
- the **game's Open77 log** (`[resource:crystal_palace] [crystal_palace] sector L1 Arrivals hall ...`),
- in the world as small **blue plates** (L1, U2, W1, ...) beside the doors.

`/cp_where` answers the sector and coordinates for whoever types it; operators can type `/cp_debug` to get a
toast on every sector change.

The palace was built at x -15000 y -5000 (the *design frame*) and moved out into space by the shift
x +0 y +15500 z +11000. The game and the logs use world coordinates; the build scripts use the design frame.

| Id | Area | Where (design frame) | Notes |
|---|---|---|---|
| NCE24 | NCART Penthouses South-West entrance | 5 x 5 m box round (-15158.2, -5176.5) turned -50 deg, z 3898..3922 |  |
| NCE23 | NCART Penthouses West entrance | 5 x 5 m box round (-15232.8, -4955.3) turned -109 deg, z 3898..3922 |  |
| NCE22 | NCART Penthouse Lobby entrance | 5 x 5 m box round (-15033.5, -4765.4) turned 180 deg, z 3898..3922 |  |
| NCE21 | NCART Penthouses East entrance | 5 x 5 m box round (-14774.8, -4926.2) turned 100 deg, z 3898..3922 |  |
| NCE20 | NCART Penthouses South-East entrance | 5 x 5 m box round (-14860.3, -5191.4) turned 28 deg, z 3898..3922 |  |
| NCE19 | NCART Grand Hotel West hall's lift | 3 x 11 m box round (-15392.0, -5168.7) turned 113 deg, z 4179..4183 |  |
| NCE19 | NCART Grand Hotel West hall's lift (2) | 5 x 5 m box round (-15399.2, -5171.8) turned 113 deg, z 4179..4191 |  |
| NCE19 | NCART Grand Hotel West hall | angle -159..-154 deg, r 410..438, z 4191..4196 |  |
| NCE18 | NCART Grand Hotel Lobby entrance | 3 x 11 m box round (-15010.8, -4573.3) turned 0 deg, z 4179..4183 |  |
| NCE18 | NCART Grand Hotel Lobby entrance (2) | 5 x 5 m box round (-15010.8, -4565.6) turned 0 deg, z 4179..4196 |  |
| NCE17 | NCART Grand Hotel East hall's lift | 3 x 11 m box round (-14581.4, -5083.3) turned -101 deg, z 4179..4183 |  |
| NCE17 | NCART Grand Hotel East hall's lift (2) | 5 x 5 m box round (-14573.8, -5084.8) turned -101 deg, z 4179..4191 |  |
| NCE17 | NCART Grand Hotel East hall | angle -12..-11 deg, r 410..438, z 4191..4196 |  |
| NCE16 | NCART Pool Deck entrance | 3 x 11 m box round (-14677.8, -5279.9) turned -130 deg, z 4179..4183 |  |
| NCE16 | NCART Pool Deck entrance (2) | 5 x 5 m box round (-14671.8, -5284.8) turned -130 deg, z 4179..4196 |  |
| NCE15 | NCART Resort Lobby entrance | 3 x 11 m box round (-15000.0, -5426.8) turned 180 deg, z 4179..4183 |  |
| NCE15 | NCART Resort Lobby entrance (2) | 5 x 5 m box round (-15000.0, -5434.6) turned 180 deg, z 4179..4196 |  |
| NCE14 | NCART Hotel Suites entrance | 3 x 11 m box round (-15291.4, -5311.8) turned 137 deg, z 4179..4183 |  |
| NCE14 | NCART Hotel Suites entrance (2) | 5 x 5 m box round (-15296.8, -5317.5) turned 137 deg, z 4179..4196 |  |
| NCE13 | NCART Palace Core entrance | 3 x 11 m box round (-15392.5, -4832.4) turned 66 deg, z 4031..4035 |  |
| NCE13 | NCART Palace Core entrance (2) | 5 x 5 m box round (-15399.6, -4829.2) turned 66 deg, z 4031..4046 |  |
| NCE12 | NCART Food Hall entrance | 3 x 11 m box round (-15159.9, -4604.3) turned 22 deg, z 4031..4035 |  |
| NCE12 | NCART Food Hall entrance (2) | 5 x 5 m box round (-15162.8, -4597.1) turned 22 deg, z 4031..4046 |  |
| NCE11 | NCART Arms Market entrance | 3 x 11 m box round (-14830.9, -4608.1) turned -23 deg, z 4031..4035 |  |
| NCE11 | NCART Arms Market entrance (2) | 5 x 5 m box round (-14827.9, -4601.0) turned -23 deg, z 4031..4046 |  |
| NCE10 | NCART Snow Realm entrance | 3 x 11 m box round (-14577.9, -4936.5) turned -80 deg, z 4031..4035 |  |
| NCE10 | NCART Snow Realm entrance (2) | 5 x 5 m box round (-14570.3, -4935.2) turned -80 deg, z 4031..4046 |  |
| NCE9 | NCART Sky Lounge entrance | 3 x 10 m box round (-14658.9, -5256.9) turned -130 deg, z 4031..4035 |  |
| NCE9 | NCART Sky Lounge entrance (2) | 5 x 5 m box round (-14653.2, -5261.7) turned -130 deg, z 4031..4046 |  |
| NCE8 | NCART Arrivals Hall entrance | 3 x 11 m box round (-15000.0, -5426.8) turned -180 deg, z 4031..4035 |  |
| NCE8 | NCART Arrivals Hall entrance (2) | 5 x 5 m box round (-15000.0, -5434.6) turned -180 deg, z 4031..4046 |  |
| NCE7 | NCART Nightclub entrance | 3 x 11 m box round (-15335.8, -5263.5) turned 130 deg, z 4031..4035 |  |
| NCE7 | NCART Nightclub entrance (2) | 5 x 5 m box round (-15341.7, -5268.4) turned 130 deg, z 4031..4046 |  |
| NCE6 | NCART Casino West entrance | 5 x 5 m box round (-15131.0, -5232.5) turned -30 deg, z 4098..4120 |  |
| NCE5 | NCART Champagne Bar entrance | 5 x 5 m box round (-15265.2, -4969.9) turned -98 deg, z 4098..4120 |  |
| NCE4 | NCART Cashier entrance | 5 x 5 m box round (-15032.2, -4735.0) turned -174 deg, z 4098..4120 |  |
| NCE3 | NCART Starlight Lounge entrance | 5 x 5 m box round (-14804.9, -4817.8) turned 132 deg, z 4098..4120 |  |
| NCE2 | NCART Table Games entrance | 5 x 5 m box round (-14738.0, -5051.3) turned 78 deg, z 4098..4120 |  |
| NCE1 | NCART Casino East entrance | 5 x 5 m box round (-14898.1, -5246.8) turned 24 deg, z 4098..4120 |  |
| LB | Casino back office | angle -129..-124 deg, r 429..438, z 4040..4047 | staff only: a warning, logged |
| T2S | Server Room | r < 11 around (-15000.0, -5000.0), z 4458..4466 | the server room over the dome's lifts (staff only, like the dome) |
| T2M | Monitoring office | angle 116..204 deg, r 11..19, z 4450..4459 | the monitoring office: the screen wall (one screen per sector) and the live staff monitor at its desks |
| T2 | Head Admin Dome | r < 19 around (-15000.0, -5000.0), z 4450..4470 | glass dome, staff only: anyone without staff/admin is moved back to the Sky Deck |
| SH | Shuttle cabin (dock 1) | x -15002..-14970, y -5064..-5052, z 4415..4420 | inside dock 1's ship; flights start and end at the docks' cabins |
| T3 | Sky Port gangway (dock 1) | x -15002..-14993, y -5052..-5033, z 4415..4420 |  |
| T3B | Sky Port gangway (dock 2) | 9 x 19 m box round (-14964.4, -4976.5) turned 120 deg, z 4415..4420 | dock 2's gangway (its two airlock doors) |
| SHB | Shuttle cabin (dock 2) | 32 x 12 m box round (-14957.1, -4958.5) turned 120 deg, z 4415..4420 | inside dock 2's ship |
| T3C | Sky Port gangway (dock 3) | 9 x 19 m box round (-15038.1, -4980.9) turned 240 deg, z 4415..4420 | dock 3's gangway (its two airlock doors) |
| SHC | Shuttle cabin (dock 3) | 32 x 12 m box round (-15057.4, -4983.6) turned 240 deg, z 4415..4420 | inside dock 3's ship |
| STU | The Sky Studio | 12 x 7 m box round (-15001.0, -4980.6) turned 180 deg, z 4415..4420 |  |
| T1 | Sky Port and Sky Deck | r < 34 around (-15000.0, -5000.0), z 4415..4445 | default arrival (`cp_go`); the round lobby (r28) |
| MT | Maintenance level | x -15013..-14982, y -5036..-5003, z 3906..3913 | the maintenance level, the Grand Lift's lowest stop (r18); staff only (moved back to the Sky Deck) |
| C0 | Grand Lift | r < 5 around (-14996.2, -5000.0), z 3902..4460 | the lift cabin itself |
| WL | West Lift | x -15008..-15002, y -5009..-5002, z 3912..4426 | the West Lift's cabin (r28c): the third lift in the main core, the Grand Lift's six public stops |
| C1 | Spoke walkway (casino ring) | x -15002..-14992, y -5420..-5002, z 4053..4066 |  |
| C2 | Spoke walkway (resort ring) | x -15002..-14992, y -5412..-5002, z 4190..4202 |  |
| C3 | Bridge to the Palace Cinema | x -15002..-14992, y -5224..-5002, z 3916..3924 |  |
| C4 | Bridge to the Galleria | x -15002..-14992, y -5258..-5002, z 4114..4122 |  |
| C5 | Bridge to the Sky Garden | x -15002..-14992, y -5232..-5002, z 4248..4256 |  |
| W1 | Palace Cinema | angle -105..-75 deg, r 224..271, z 3908..3952 |  |
| W2 | Galleria | angle -105..-75 deg, r 256..290, z 4114..4137 |  |
| VP | Platinum Room (VIP) | angle -6..12 deg, r 281..295, z 4114..4126 |  |
| VH | High Limit (VIP) | angle 149..166 deg, r 281..295, z 4114..4126 |  |
| VS | Private Salon (VIP) | angle 197..211 deg, r 281..295, z 4114..4126 |  |
| W2C | Galleria Casino | angle -75..255 deg, r 264..295, z 4114..4126 |  |
| W3 | Sky Garden | angle -105..-75 deg, r 230..263, z 4248..4278 |  |
| L4 | Nightclub | angle -150..-129 deg, r 410..438, z 4040..4066 |  |
| L2 | West casino | angle -129..-96 deg, r 410..438, z 4040..4066 |  |
| L1 | Arrivals hall | angle -96..-84 deg, r 410..438, z 4040..4066 | the old arrival hall |
| L3 | East casino | angle -84..-51 deg, r 410..438, z 4040..4066 |  |
| L5 | Sky Lounge | angle -51..-30 deg, r 410..438, z 4040..4066 |  |
| L6 | Terrarium | angle -30..-3 deg, r 410..438, z 4040..4066 |  |
| U4 | Hotel suites | angle -150..-117 deg, r 410..438, z 4188..4214 | the suites are private copies too |
| U3 | Spa | angle -117..-96 deg, r 410..438, z 4188..4214 |  |
| U1 | Resort lobby | angle -96..-84 deg, r 410..438, z 4188..4214 |  |
| U2 | Pool deck and Sky Bar | angle -84..-30 deg, r 410..438, z 4188..4214 |  |
| U5 | Staff area | angle -30..-12 deg, r 410..438, z 4188..4214 | staff only: a warning, logged |
| SR | Staff Residences bridge | x -15008..-14998, y -4997..-4964, z 4393..4401 | the bridge from the North Lift's Staff Residences stop; staff only (moved back to the Sky Deck) |
| SL | Staff Residences lobby | angle 70..110 deg, r 42..83, z 4393..4409 | staff only (moved back to the Sky Deck) |
| SR1 | Staff Residence 1 (Gold Empire) | angle 110..150 deg, r 42..83, z 4393..4409 | a staff residence; staff only (moved back to the Sky Deck) |
| SR2 | Staff Residence 2 (Jade Garden) | angle 150..190 deg, r 42..83, z 4393..4409 | a staff residence; staff only (moved back to the Sky Deck) |
| SR3 | Staff Residence 3 (Midnight Violet) | angle -170..-130 deg, r 42..83, z 4393..4409 | a staff residence; staff only (moved back to the Sky Deck) |
| SR4 | Staff Residence 4 (Arasaka Noir) | angle -130..-90 deg, r 42..83, z 4393..4409 | a staff residence; staff only (moved back to the Sky Deck) |
| SR5 | Staff Residence 5 (Konpeki White) | angle -90..-50 deg, r 42..83, z 4393..4409 | a staff residence; staff only (moved back to the Sky Deck) |
| SR6 | Staff Residence 6 (Gold Empire) | angle -50..-10 deg, r 42..83, z 4393..4409 | a staff residence; staff only (moved back to the Sky Deck) |
| SR7 | Staff Residence 7 (Jade Garden) | angle -10..30 deg, r 42..83, z 4393..4409 | a staff residence; staff only (moved back to the Sky Deck) |
| SR8 | Staff Residence 8 (Midnight Violet) | angle 30..70 deg, r 42..83, z 4393..4409 | a staff residence; staff only (moved back to the Sky Deck) |
| SP | Staff promenade | angle -180..180 deg, r 36..42, z 4393..4402 | staff only (moved back to the Sky Deck) |
| C6 | North Lift | r < 4 around (-15003.8, -4999.5), z 3944..4460 | the North Lift's cabin |
| OB | Opera bridge | x -15010..-14998, y -4996..-4939, z 3948..3957 |  |
| OH | Holo Opera House | x -15050..-14958, y -4939..-4809, z 3943..4014 |  |
| C7 | North walkway (casino ring) | x -15008..-14998, y -4997..-4590, z 4053..4066 |  |
| C8 | North walkway (resort ring) | x -15008..-14990, y -4997..-4590, z 4190..4202 |  |
| L9 | Arms Market | angle 51..84 deg, r 410..438, z 4040..4066 | shooting range at the far end (51..57.5) |
| L7 | North Hall | angle 84..96 deg, r 410..438, z 4040..4066 |  |
| L8 | Food Hall | angle 96..129 deg, r 410..438, z 4040..4066 |  |
| U6 | Grand Hotel lobby | angle 84..96 deg, r 410..438, z 4188..4214 |  |
| HE | Grand Hotel east wing | angle -10..84 deg, r 410..438, z 4188..4197 | rooms 1-236 (private copies: see the hotel section) |
| HW | Grand Hotel west wing | angle 96..201 deg, r 410..438, z 4188..4197 | rooms 237-500 (private copies) |
| L10 | Snow Realm | angle -3..51 deg, r 410..438, z 4040..4066 | the Snow Realm: igloos, the Ice Bar, hot tubs, fire lounges, snowfall |
| MB | Medbay | angle 129..141 deg, r 410..438, z 4040..4049 |  |
| RC | The Palace Core | angle 141..171 deg, r 410..438, z 4040..4064 |  |
| CQ | Crew quarters | angle 171..186 deg, r 410..438, z 4040..4047 |  |
| CN | Cloud Nine | angle 186..210 deg, r 410..438, z 4040..4050 |  |
| NCS1 | NCART Casino East station | 73 x 23 m box round (-14888.2, -5251.1) turned 24 deg, z 4095..4105 |  |
| NCS2 | NCART Table Games station | 73 x 23 m box round (-14731.1, -5057.1) turned 78 deg, z 4095..4105 |  |
| NCS3 | NCART Starlight Lounge station | 73 x 23 m box round (-14795.7, -4816.1) turned 132 deg, z 4095..4105 |  |
| NCS4 | NCART Cashier station | 73 x 23 m box round (-15028.7, -4726.6) turned -174 deg, z 4095..4105 |  |
| NCS5 | NCART Champagne Bar station | 73 x 23 m box round (-15272.5, -4964.1) turned -98 deg, z 4095..4105 |  |
| NCS6 | NCART Casino West station | 73 x 23 m box round (-15137.4, -5238.0) turned -30 deg, z 4095..4105 |  |
| NCS7 | NCART Nightclub station | 73 x 23 m box round (-15317.2, -5266.1) turned 130 deg, z 4027..4037 |  |
| NCS8 | NCART Arrivals Hall station | 73 x 23 m box round (-15000.0, -5414.1) turned -180 deg, z 4027..4037 |  |
| NCS9 | NCART Sky Lounge station | 73 x 23 m box round (-14682.8, -5266.1) turned -130 deg, z 4027..4037 |  |
| NCS10 | NCART Snow Realm station | 73 x 23 m box round (-14592.2, -4928.1) turned -80 deg, z 4027..4037 |  |
| NCS11 | NCART Arms Market station | 73 x 23 m box round (-14838.2, -4618.9) turned -23 deg, z 4027..4037 |  |
| NCS12 | NCART Food Hall station | 73 x 23 m box round (-15155.1, -4616.1) turned 22 deg, z 4027..4037 |  |
| NCS13 | NCART Palace Core station | 73 x 23 m box round (-15378.3, -4831.6) turned 66 deg, z 4027..4037 |  |
| NCS14 | NCART Hotel Suites station | 73 x 23 m box round (-15282.4, -5302.8) turned 137 deg, z 4176..4186 |  |
| NCS15 | NCART Resort Lobby station | 73 x 23 m box round (-15000.0, -5414.1) turned 180 deg, z 4176..4186 |  |
| NCS16 | NCART Pool Deck station | 73 x 23 m box round (-14682.8, -5266.1) turned -130 deg, z 4176..4186 |  |
| NCS17 | NCART Grand Hotel East station | 73 x 23 m box round (-14593.9, -5080.8) turned -101 deg, z 4176..4186 |  |
| NCS18 | NCART Grand Hotel Lobby station | 73 x 23 m box round (-15000.0, -4585.9) turned 0 deg, z 4176..4186 |  |
| NCS19 | NCART Grand Hotel West station | 73 x 23 m box round (-15380.3, -5163.6) turned 113 deg, z 4176..4186 |  |
| NCS20 | NCART Penthouses South-East station | 73 x 23 m box round (-14887.6, -5211.3) turned 28 deg, z 3895..3905 |  |
| NCS21 | NCART Penthouses East station | 73 x 23 m box round (-14764.3, -4958.4) turned 100 deg, z 3895..3905 |  |
| NCS22 | NCART Penthouse Lobby station | 73 x 23 m box round (-15000.0, -4760.7) turned 180 deg, z 3895..3905 |  |
| NCS23 | NCART Penthouses West station | 73 x 23 m box round (-15226.3, -4922.1) turned -109 deg, z 3895..3905 |  |
| NCS24 | NCART Penthouses South-West station | 73 x 23 m box round (-15183.3, -5153.8) turned -50 deg, z 3895..3905 |  |
| NCR | NCART car | 31 x 8 m box round (-15189.2, -4810.8) turned -135 deg, z 4096..4104 |  |
| LX | Ring L (unbuilt stretch) | angle -180..180 deg, r 410..438, z 4040..4066 | parts of ring L nobody has built yet |
| UX | Ring U (unbuilt stretch) | angle -180..180 deg, r 410..438, z 4188..4214 | parts of ring U nobody has built yet |
| CD | Cinema level lift deck | x -15012..-15002, y -5010..-5009, z 3916..3924 |  |
| CD | Cinema level lift deck | x -15012..-15008, y -5009..-5004, z 3916..3924 |  |
| CD | Cinema level lift deck | x -14992..-14986, y -5010..-5004, z 3916..3924 |  |
| CD | Cinema level lift deck | x -15012..-14986, y -4997..-4990, z 3916..3924 |  |
| CD | Cinema level lift deck | x -15012..-15008, y -5004..-5002, z 3916..3924 |  |
| CD | Cinema level lift deck | x -15012..-15007, y -5002..-4997, z 3916..3924 |  |
| CD | Cinema level lift deck | x -14993..-14986, y -5004..-4997, z 3916..3924 |  |
| C9 | Bridge to the Penthouses | x -15002..-14992, y -4990..-4776, z 3916..3924 |  |
| CE | East bridge (cinema level) | x -14986..-14776, y -5005..-4995, z 3916..3924 |  |
| CW | West bridge (cinema level) | x -15224..-15012, y -5005..-4995, z 3916..3924 |  |
| PL | Penthouse lobby | angle 86..94 deg, r 230..271, z 3916..3932 |  |
| PH01 | Penthouse 1 (Arasaka Noir) | angle -75..-67 deg, r 230..271, z 3916..3932 |  |
| PH02 | Penthouse 2 (Konpeki White) | angle -67..-59 deg, r 230..271, z 3916..3932 |  |
| NCH20 | NCART hall (Penthouses South-East) | angle -59..-51 deg, r 230..271, z 3916..3932 |  |
| PH04 | Penthouse 4 (Jade Garden) | angle -51..-43 deg, r 230..271, z 3916..3932 |  |
| PH05 | Penthouse 5 (Midnight Violet) | angle -43..-35 deg, r 230..271, z 3916..3932 |  |
| PH06 | Penthouse 6 (Arasaka Noir) | angle -35..-27 deg, r 230..271, z 3916..3932 |  |
| PH07 | Penthouse 7 (Konpeki White) | angle -27..-19 deg, r 230..271, z 3916..3932 |  |
| PH08 | Penthouse 8 (Gold Empire) | angle -19..-11 deg, r 230..271, z 3916..3932 |  |
| PH09 | Penthouse 9 (Jade Garden) | angle -11..-3 deg, r 230..271, z 3916..3932 |  |
| PH10 | Penthouse 10 (Midnight Violet) | angle -3..6 deg, r 230..271, z 3916..3932 |  |
| PH11 | Penthouse 11 (Arasaka Noir) | angle 6..14 deg, r 230..271, z 3916..3932 |  |
| NCH21 | NCART hall (Penthouses East) | angle 14..22 deg, r 230..271, z 3916..3932 |  |
| PH13 | Penthouse 13 (Gold Empire) | angle 22..30 deg, r 230..271, z 3916..3932 |  |
| PH14 | Penthouse 14 (Jade Garden) | angle 30..38 deg, r 230..271, z 3916..3932 |  |
| PH15 | Penthouse 15 (Midnight Violet) | angle 38..46 deg, r 230..271, z 3916..3932 |  |
| PH16 | Penthouse 16 (Arasaka Noir) | angle 46..54 deg, r 230..271, z 3916..3932 |  |
| PH17 | Penthouse 17 (Konpeki White) | angle 54..62 deg, r 230..271, z 3916..3932 |  |
| PH18 | Penthouse 18 (Gold Empire) | angle 62..70 deg, r 230..271, z 3916..3932 |  |
| PH19 | Penthouse 19 (Jade Garden) | angle 70..78 deg, r 230..271, z 3916..3932 |  |
| PH20 | Penthouse 20 (Midnight Violet) | angle 78..86 deg, r 230..271, z 3916..3932 |  |
| NCH22 | NCART hall (Penthouse Lobby) | angle 94..102 deg, r 230..271, z 3916..3932 |  |
| PH22 | Penthouse 22 (Konpeki White) | angle 102..110 deg, r 230..271, z 3916..3932 |  |
| PH23 | Penthouse 23 (Gold Empire) | angle 110..118 deg, r 230..271, z 3916..3932 |  |
| PH24 | Penthouse 24 (Jade Garden) | angle 118..126 deg, r 230..271, z 3916..3932 |  |
| PH25 | Penthouse 25 (Midnight Violet) | angle 126..134 deg, r 230..271, z 3916..3932 |  |
| PH26 | Penthouse 26 (Arasaka Noir) | angle 134..142 deg, r 230..271, z 3916..3932 |  |
| PH27 | Penthouse 27 (Konpeki White) | angle 142..150 deg, r 230..271, z 3916..3932 |  |
| PH28 | Penthouse 28 (Gold Empire) | angle 150..158 deg, r 230..271, z 3916..3932 |  |
| PH29 | Penthouse 29 (Jade Garden) | angle 158..166 deg, r 230..271, z 3916..3932 |  |
| NCH23 | NCART hall (Penthouses West) | angle 166..174 deg, r 230..271, z 3916..3932 |  |
| PH31 | Penthouse 31 (Arasaka Noir) | angle 174..183 deg, r 230..271, z 3916..3932 |  |
| PH32 | Penthouse 32 (Konpeki White) | angle 183..191 deg, r 230..271, z 3916..3932 |  |
| PH33 | Penthouse 33 (Gold Empire) | angle 191..199 deg, r 230..271, z 3916..3932 |  |
| PH34 | Penthouse 34 (Jade Garden) | angle 199..207 deg, r 230..271, z 3916..3932 |  |
| PH35 | Penthouse 35 (Midnight Violet) | angle 207..215 deg, r 230..271, z 3916..3932 |  |
| PH36 | Penthouse 36 (Arasaka Noir) | angle 215..223 deg, r 230..271, z 3916..3932 |  |
| NCH24 | NCART hall (Penthouses South-West) | angle 223..231 deg, r 230..271, z 3916..3932 |  |
| PH38 | Penthouse 38 (Gold Empire) | angle 231..239 deg, r 230..271, z 3916..3932 |  |
| PH39 | Penthouse 39 (Jade Garden) | angle 239..247 deg, r 230..271, z 3916..3932 |  |
| PH40 | Penthouse 40 (Midnight Violet) | angle 247..255 deg, r 230..271, z 3916..3932 |  |
| PP | Penthouse promenade | angle -75..255 deg, r 224..230, z 3916..3925 |  |

Angles are measured about the rings' axis (design x -15000, y -5000), counter-clockwise from east; -90 is
south, where the Grand Lift's walkways run. Ring L is the casino ring (floor 4042), ring U the resort ring
(walk 4192), W1-W3 the wheel rims, T the top of the station.

## Grand Lift stops

- Maintenance (staff only) -- floor 3908.0 (world z 14908.0)
- Palace Cinema - Penthouses -- floor 3918.0 (world z 14918.0)
- Casino Ring -- floor 4055.0 (world z 15055.0)
- Galleria -- floor 4116.0 (world z 15116.0)
- Resort Ring -- floor 4192.0 (world z 15192.0)
- Sky Garden -- floor 4250.0 (world z 15250.0)
- Sky Port - Sky Deck -- floor 4416.0 (world z 15416.0)
- Head Admin Dome (staff only) -- floor 4451.0 (world z 15451.0)

## North Lift stops

- Holo Opera House -- floor 3950.0 (world z 14950.0)
- Food Hall - Arms Market -- floor 4055.0 (world z 15055.0)
- Grand Hotel -- floor 4192.0 (world z 15192.0)
- Staff Residences (staff only) -- floor 4395.0 (world z 15395.0)
- Sky Port - Sky Deck -- floor 4416.0 (world z 15416.0)
- Head Admin Dome (staff only) -- floor 4451.0 (world z 15451.0)

## West Lift stops

- Palace Cinema - Penthouses -- floor 3918.0 (world z 14918.0)
- Casino Ring -- floor 4055.0 (world z 15055.0)
- Galleria -- floor 4116.0 (world z 15116.0)
- Resort Ring -- floor 4192.0 (world z 15192.0)
- Sky Garden -- floor 4250.0 (world z 15250.0)
- Sky Port - Sky Deck -- floor 4416.0 (world z 15416.0)

## Grand Hotel rooms

- Grand Hotel east wing (HE): rooms 1-236, from the lobby end outwards, odd numbers on the glass side, even across the corridor
- Grand Hotel west wing (HW): rooms 237-500, from the lobby end outwards, odd numbers on the glass side, even across the corridor
- `/room` checks you in (the lowest free number) or takes you back to your room; `/room leave` checks out;
  `/room invite <id>` lets that player into your copy; `/room info` says which room you have.
- Every room is private: whoever walks into one gets a copy of it to themselves; the owner of a room and the
  people they invited share the owner's copy. The older suites (U4) are private copies too.

