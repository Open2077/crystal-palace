-- open77_ncart: the server owner's settings. Loaded on both sides (the players' games read the same file: nothing secret
-- belongs here). Change a value, then restart the resource (`ensure open77_ncart` on the server console); players get the
-- new file the next time they join.
Ncart = Ncart or {}
Ncart.config = {
    enabled = true,                -- false: no trains drawn, no station cards, no rides -- and the base game's own NCART
                                   -- is left as it is (baseGame below applies only while this is on)
    command = "citycart",          -- /ncart <station>: ride from the station you are at (everyone); /ncart alone lists them
    notifyTitle = "NCART",         -- the title on the players' notifications

    -- the ride
    body = "client",               -- who moves the rider's body with the car: "client" (the rider's own game, every frame,
                                   -- the smoothest) or "server" (this server, every hopMs: for games that cannot)
    watchM = 60.0,                 -- the rider's game moves the body: one found further than this from the car ... (1.2.0:
                                   -- the view outside stands up to 44 m from the rider's car, at the train's other end)
    watchMisses = 3,               -- ... this many seconds in a row, and the server moves it from then on
    hopMs = 1000,                  -- the server's moves (when it moves the body) this often ...
    leadS = 0.5,                   -- ... to where the car will be this many seconds later
    ackMs = 10000,                 -- a game that has not taken the view in the car by then: the server moves its body (1.1.3: 6000 -> 10000, a game at 13 frames a second takes longer)
    seatLeadS = 5.0,               -- 1.1.6: ... and the rider is seated for the others no later than this long before the train leaves
    releaseMs = 800,               -- at a stop, the view is let go this long before the body is set down in the hall
    leaveM = 70.0,                 -- a rider waiting for a train this far from the station (hall or platform): journey over
    waitMaxS = 1500.0,             -- no journey whose first train is further off than this
    cooldownMs = 4000,             -- per player, between the end of a journey and the next
    sounds = true,                 -- the game's own NCART sounds in the car and at the stop list (false: none at all)
    -- 1.1.7: the train's sounds: the game's own Wwise events by name, a list a slot (played together; {} = none).
    -- /ncart_sounds in the game plays every one NCART can use in turn (a sound check); the log names what played when
    sound = {
        cabin = {                  -- in the car (the rider's own game)
            idle = { "v_metro_ue_int_enter" },                                  -- standing at a station (loops)
            doorsClose = { "dev_doors_metro_station_close" },                   -- the doors closing (4 s before it leaves)
            depart = { "v_metro_ue_int_speed_up", "q306_sc_09_monorail_start" }, -- pulling away (departS; loops)
            run = { "q306_02a_cosmodrome_train_loop" },                         -- running between stations (loops)
            runStop = { "q306_02a_cosmodrome_train_loop_stop" },                -- the running sound's own end
            brake = { "v_metro_ue_int_slow_down", "q306_sc_09_monorail_stop" },  -- braking into a station
            doorsOpen = { "dev_doors_metro_station_open" },                     -- the doors opening as it stands
            off = { "v_metro_ue_int_exit" },                                    -- the ride's end
        },
        outside = {                -- near a train a player is not riding
            run = { "v_metro_default_traffic_01_start" },                       -- running (loops)
            stop = { "v_metro_default_traffic_01_stop" },                       -- the running sound's end
            doorsOpen = { "dev_doors_metro_station_open" },
            doorsClose = { "dev_doors_metro_station_close" },
        },
        departS = 7.0,             -- pulling away this long after the train leaves, then running
        brakeS = 11.0,             -- the brake sounds start this long before the train stands
        outsideM = 60.0,           -- a train this close is heard outside (and until 20 m further) ...
        doorsM = 25.0,             -- ... its doors this close
    },
    viewSync = 1,                  -- 1.1.2: the view in the car against the car as this game draws it. The car's props
                                   -- show a frame after they are placed, the body's move (and the view on it) in the frame
                                   -- it is made: 1 = the body put where the car was placed the frame before (the car as
                                   -- drawn: in step), 2 = both on the same frame's pose (1.1.0 and 1.1.1: the car shook
                                   -- round the rider while the city slid by smoothly), 3 = the car put where the body was
                                   -- the frame before. /ncart_sync 1..3 changes it on one game, to try on a PC

    -- the riders seen in their seats by everyone (an Open77 with framed placements -- Open77.frames -- on the server and
    -- in the games; on an older one riders are hidden from the others for the ride, as in 1.0)
    seats = {
        animate = true,            -- false: hidden from the others for the ride, as in 1.0
        profile = "chair",         -- the Open77 animation a rider sits in: "chair" is the game's sit_chair_lean180 pose, the
        clip = "",                 -- one the game's own metro ride seats V in ("" = the profile's own clip)
        x = 1.47,                  -- a seat: the rider's root this far from the aisle's middle (m) ...
        z = 0.02,                  -- ... this far over the car's floor (m) ...
        yaw = 90.0,                -- ... turned this far to the aisle (degrees). ncart_seat on the console tunes them live
                                   -- (1.1.4: the car's own benches -- shared/timetable.lua's CC.BENCHES; the game's metro
                                   -- ride seats V 1.44..1.54 m out; 1.1.0-1.1.3 had 1.2, in front of the cushions)
        perBench = 3,              -- riders a bench (2..4): four benches a side, two sides, two cars -- 48 a train
        showSelf = true,           -- the rider sees their own body in its seat from the aisle, the front and outside (V)
        standProfile = "wait",     -- 1.2.0: the Open77 animation a rider who stood up (G) is seen in by the others
    },

    -- 1.1.5: standing up in the train (G, rebindable: once to stand, again to sit back down in your seat) and walking in
    -- the car -- the aisle and the door bays, the benches, walls, doors and the car's ends hard edges. 1.1.6: the mouse (a
    -- gamepad's right stick) looks round. 1.2.0: the others see a rider who is up stand where they stopped, from the train's
    -- next stop on (at once when nobody else rides in it); mouse, pad and invertY hold for the seated rider's look too
    walk = {
        enabled = true,
        speed = 1.4,               -- walking (m/s) ...
        runSpeed = 2.6,            -- ... with SHIFT held
        mouse = 5.0,               -- 1.1.6: the mouse's turn, as the game's own mouse sensitivity (5: its default)
        pad = 18.0,                -- 1.1.6: a gamepad's right stick's turn, as the game's own (18: its default)
        invertY = false,           -- 1.1.6: true: the mouse pushed away looks down
    },

    boards = true,                 -- 1.2.0: the departure boards in the stations' halls show the trains' times (they are the world
                                   -- package open77_ncart_city's: without it on the server nothing is drawn)

    -- a rider set down in a station's hall: the landing is watched (the game may still be streaming the floor in)
    landing = {
        guardMs = 12000,           -- watched this long after the set-down
        everyMs = 250,             -- looked at this often
        dropM = 3.0,               -- more than this below the mark ...
        nearM = 8.0,               -- ... within this of it: put back on the mark
        maxPins = 3,               -- at most this many put-backs
        fallShield = true,         -- fall damage off while riding and landing (given back after; a player who already
                                   -- had it off keeps it off)
    },

    -- the base game's own NCART, which would otherwise run beside this one
    baseGame = {
        disableGates = false,      -- the prompts of the base game's NCART gates off (its own metro and fast travel would
                                   -- take a player away on their own, past this server's trains)
        removeTrains = false,      -- the base game's own trains on the city's rails removed round each player (they run on
                                   -- the same rails as this server's trains, through them)
        trainScanMs = 2000,        -- how often each game looks round its player for them on a platform (never in the train,
                                   -- a hall or a street; the first look 3 s after the player steps on): a 50 m look. One
                                   -- that costs more than 2 ms stretches the wait; the first over 8 ms ends the looks for
                                   -- that game (/ncart_basegame on looks again)
    },
}
