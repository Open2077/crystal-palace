-- Crystal Palace table games (r21): settings both sides read. Times are milliseconds, distances metres, money is
-- casino chips (the casino's own play chips: kept per player by the server, never the server's money).
CasinoConfig = {
    version = "1.4.0",

    -- the chips wallet (server/wallet.lua): a new player starts with `start`; once a day (UTC) the cashier tops a
    -- wallet that is under `daily` back up to `daily`
    wallet = { start = 10000, daily = 10000, prefix = "chips:", maxBalance = 100000000 },

    reach = {
        hint = 1.5,          -- the seat prompt shows this close to a free seat (the player's game)
        sitServer = 4.0,     -- the server seats a player who stands this close to the seat (its own position)
        keepSeat = 6.0,      -- a seated player found farther than this from the seat is stood up (teleported, ...)
        watch = 22.0,        -- a game renders and follows the tables this close
        watchServer = 40.0,  -- the server sends a table's play to games this close (it checks the position itself)
        cashier = 2.2,       -- the cashier's window answers this close
    },

    -- how a player sits at a seat of each type: the animation profile and where its anchor goes from the seat's spot
    -- (forward: towards the table; up: above the floor). Staff can tune these live: /cp_tables pose <type> <fwd> <up>
    poses = {
        -- r44: the seat's front edge, from the model's middle (where the game anchors its own sitters: generator/data/
        -- r44_seats.json in the palace's repository); 0.0 before: people sat in the chairs' backs
        chair = { profile = "chair", forward = 0.317, up = 0.0 },
        stool = { profile = "barsit", forward = 0.174, up = 0.0 },
        stand = { profile = "idle", forward = 0.10, up = 0.0 },     -- ring L: at the table's edge, clear of its collision
    },

    -- players.animations.control is not everywhere: without it the player stands where they are, still plays
    seatAnimation = true,

    blackjack = {
        decks = 6, penetration = 0.75,          -- a fresh shoe once three quarters are dealt
        betMs = 20000, insuranceMs = 10000, turnMs = 20000,
        dealStepMs = 450, dealerStepMs = 900, revealMs = 900, settleMs = 6500,
        maxHands = 4,                           -- splits up to four hands
        doubleAfterSplit = true, resplitAces = false,
        blackjackPays = { 3, 2 },
    },
    baccarat = {
        decks = 8, penetration = 0.80,
        betMs = 20000, dealStepMs = 900, settleMs = 6500,
        bankerCommission = 0.05,                -- banker wins pay 19:20
        tiePays = 8, pairPays = 11, roads = 60,
    },
    roulette = {
        betMs = 25000, spinMs = 9000, settleMs = 6500, history = 20,
    },
    craps = {
        betMs = 14000,                          -- before each roll; the shooter can roll sooner
        shooterMs = 30000,                      -- a shooter who will not roll passes the dice
        rollMs = 2800, resultMs = 2600,
        odds = { [4] = 3, [5] = 4, [6] = 5, [8] = 5, [9] = 4, [10] = 3 },   -- 3-4-5x odds
        history = 16,
    },
    poker = {
        buyInMin = 20, buyInMax = 100, buyInDefault = 100,   -- big blinds
        turnMs = 25000, betweenMs = 5000, dealStepMs = 260, streetMs = 1200, showdownMs = 7000,
        sitOutHands = 5,                        -- sitting out this many hands gives the seat up
        history = 12,
    },

    -- r29: pool, 8-ball at the palace's pool tables (friendly: no chips). shotMs: the shot clock; afterShotMs: the beat
    -- after the balls stop; overMs: a game's result shown before the next rack; timeoutsToStand: shot clocks run out in
    -- a row before the player is stood up
    pool = { shotMs = 60000, afterShotMs = 700, overMs = 7000, timeoutsToStand = 3 },

    -- r36: the slot machines (server/slots.lua, shared/slots.lua: four games). spinMs: the reels turn this long on the
    -- player's screen (the next spin waits for them); featureMs: a spin that wins free spins or the jackpot, longer;
    -- bets: the stakes a machine offers (within its limits); the progressive jackpot (NIGHT CITY JACKPOT's machines, one
    -- pool): seeded with jackpotSeed, fed jackpotShare of every stake, kept in the resource's store.
    slots = { spinMs = 2400, featureMs = 4200, bets = { 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000 },
              jackpotSeed = 25000, jackpotShare = 0.015 },

    flushMs = 100,           -- table updates go out at most this often
    tickMs = 100,
    idleDropMs = 90000,      -- a table nobody sits at or watches is forgotten after this
    rate = { perSecond = 15, burst = 40 },      -- asks a player's game may send (chips clicked fast included)

    -- staff: /cp_tables (status, reset, pose); admins: /cp_chips (look at and change a wallet)
    staff = { "crystal_palace.staff", "crystal_palace.admin", "command.cp_tables" },
    -- r22: who may sit at the VIP rooms' tables (any of these; crystal_palace's own "vip" guard keeps the same list)
    vip = { "crystal_palace.vip", "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" },
    admin = { "crystal_palace.admin", "command.cp_chips" },

    log = { summaryMs = 300000 },
}
