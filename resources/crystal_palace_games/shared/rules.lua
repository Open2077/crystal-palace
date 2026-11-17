-- Crystal Palace table games (r21): the rules every game plays by -- cards, shoes, hand values, the poker evaluator,
-- baccarat's drawing rules, roulette's and craps' payouts, chips. Pure functions (no Open77 call): the server deals and
-- settles with them, the players' games show totals with them, the tests check them against brute force.
CasinoRules = {}
local R = CasinoRules

R.RANKS = { "A", "2", "3", "4", "5", "6", "7", "8", "9", "T", "J", "Q", "K" }
R.SUITS = { "S", "H", "D", "C" }
R.CHIPS = { 5000, 1000, 500, 100, 25, 5, 1 }          -- the chip values, biggest first
local RANKV = { ["2"] = 2, ["3"] = 3, ["4"] = 4, ["5"] = 5, ["6"] = 6, ["7"] = 7, ["8"] = 8, ["9"] = 9, T = 10, J = 11,
                Q = 12, K = 13, A = 14 }
local RANKNAME = { [2] = "Two", [3] = "Three", [4] = "Four", [5] = "Five", [6] = "Six", [7] = "Seven", [8] = "Eight",
                   [9] = "Nine", [10] = "Ten", [11] = "Jack", [12] = "Queen", [13] = "King", [14] = "Ace" }
local PLURAL = { [6] = "Sixes" }

function R.valid(card)
    return type(card) == "string" and #card == 2 and RANKV[card:sub(1, 1)] ~= nil and ("SHDC"):find(card:sub(2, 2), 1, true) ~= nil
end
function R.rank(card) return RANKV[card:sub(1, 1)] end
function R.suit(card) return card:sub(2, 2) end

--- A shoe of `decks` decks, shuffled (Fisher-Yates) with rnd(n) -> 1..n (math.random by default).
function R.shoe(decks, rnd)
    rnd = rnd or math.random
    local s = {}
    for _ = 1, decks do
        for _, su in ipairs(R.SUITS) do
            for _, ra in ipairs(R.RANKS) do s[#s + 1] = ra .. su end
        end
    end
    for i = #s, 2, -1 do
        local j = rnd(i)
        s[i], s[j] = s[j], s[i]
    end
    return s
end

-- ------------------------------------------------------------------------------------------------ blackjack
function R.bjCardValue(card)
    local r = card:sub(1, 1)
    if r == "A" then return 1 end
    if r == "T" or r == "J" or r == "Q" or r == "K" then return 10 end
    return tonumber(r)
end

--- The best total of a blackjack hand and whether it is soft (an ace counted 11).
function R.bjTotal(cards)
    local t, aces = 0, 0
    for _, c in ipairs(cards) do
        local v = R.bjCardValue(c)
        t = t + v
        if v == 1 then aces = aces + 1 end
    end
    if aces > 0 and t + 10 <= 21 then return t + 10, true end
    return t, false
end

function R.bjIsBlackjack(cards)
    if #cards ~= 2 then return false end
    local t = R.bjTotal(cards)
    return t == 21
end

--- What the dealer does on this hand: "hit" below 17, "stand" on every 17 (S17) and above.
function R.bjDealerHits(cards)
    local t = R.bjTotal(cards)
    return t < 17
end

-- ------------------------------------------------------------------------------------------------ baccarat
function R.bacPoint(card)
    local v = R.bjCardValue(card)
    if v >= 10 then return 0 end
    return v
end

function R.bacTotal(cards)
    local t = 0
    for _, c in ipairs(cards) do t = t + R.bacPoint(c) end
    return t % 10
end

--- Punto banco's tableau: does the player draw a third card on two cards totalling p (no natural on either side)?
function R.bacPlayerDraws(p) return p <= 5 end

--- Does the banker draw, with two cards totalling b, given the player's third card's point (nil: the player stood)?
function R.bacBankerDraws(b, p3)
    if p3 == nil then return b <= 5 end
    if b <= 2 then return true end
    if b == 3 then return p3 ~= 8 end
    if b == 4 then return p3 >= 2 and p3 <= 7 end
    if b == 5 then return p3 >= 4 and p3 <= 7 end
    if b == 6 then return p3 == 6 or p3 == 7 end
    return false
end

--- Play a whole coup from a draw function: returns player cards, banker cards, the winner ("player", "banker", "tie").
function R.bacCoup(draw)
    local P, B = { draw() }, { draw() }
    P[2], B[2] = draw(), draw()
    local p, b = R.bacTotal(P), R.bacTotal(B)
    if p < 8 and b < 8 then
        local p3
        if R.bacPlayerDraws(p) then
            P[3] = draw()
            p3 = R.bacPoint(P[3])
        end
        if R.bacBankerDraws(b, p3) then B[3] = draw() end
    end
    p, b = R.bacTotal(P), R.bacTotal(B)
    return P, B, (p > b and "player") or (b > p and "banker") or "tie"
end

function R.isPair(cards)
    return #cards >= 2 and cards[1]:sub(1, 1) == cards[2]:sub(1, 1)
end

-- ------------------------------------------------------------------------------------------------ poker
-- A 5-card hand's score: { category, tiebreakers... } compared lexicographically; categories 0 high card .. 8 straight flush.
R.CATEGORY = { [0] = "High card", "Pair", "Two pair", "Three of a kind", "Straight", "Flush", "Full house",
               "Four of a kind", "Straight flush" }

local function score5(cards)
    local ranks, suits, counts = {}, {}, {}
    for i, c in ipairs(cards) do
        local r = RANKV[c:sub(1, 1)]
        ranks[i] = r
        suits[c:sub(2, 2)] = (suits[c:sub(2, 2)] or 0) + 1
        counts[r] = (counts[r] or 0) + 1
    end
    table.sort(ranks, function(a, b) return a > b end)
    local flush = false
    for _, n in pairs(suits) do if n == 5 then flush = true end end
    local uniq = {}
    for r in pairs(counts) do uniq[#uniq + 1] = r end
    table.sort(uniq, function(a, b) return a > b end)
    local straightHigh = nil
    if #uniq == 5 then
        if uniq[1] - uniq[5] == 4 then straightHigh = uniq[1]
        elseif uniq[1] == 14 and uniq[2] == 5 and uniq[5] == 2 then straightHigh = 5 end   -- the wheel A-2-3-4-5
    end
    if straightHigh and flush then return { 8, straightHigh } end
    -- groups by (count desc, rank desc)
    local groups = {}
    for r, n in pairs(counts) do groups[#groups + 1] = { n = n, r = r } end
    table.sort(groups, function(a, b) if a.n ~= b.n then return a.n > b.n end return a.r > b.r end)
    if groups[1].n == 4 then return { 7, groups[1].r, groups[2].r } end
    if groups[1].n == 3 and groups[2].n == 2 then return { 6, groups[1].r, groups[2].r } end
    if flush then return { 5, ranks[1], ranks[2], ranks[3], ranks[4], ranks[5] } end
    if straightHigh then return { 4, straightHigh } end
    if groups[1].n == 3 then return { 3, groups[1].r, groups[2].r, groups[3].r } end
    if groups[1].n == 2 and groups[2].n == 2 then return { 2, groups[1].r, groups[2].r, groups[3].r } end
    if groups[1].n == 2 then return { 1, groups[1].r, groups[2].r, groups[3].r, groups[4].r } end
    return { 0, ranks[1], ranks[2], ranks[3], ranks[4], ranks[5] }
end
R.score5 = score5

--- -1, 0 or 1 as score a is worse than, equal to or better than score b.
function R.compare(a, b)
    for i = 1, math.max(#a, #b) do
        local x, y = a[i] or 0, b[i] or 0
        if x ~= y then return x > y and 1 or -1 end
    end
    return 0
end

--- The best five of up to seven cards: score, the five cards.
function R.best(cards)
    local n = #cards
    assert(n >= 5 and n <= 7, "best() wants 5 to 7 cards")
    local best, bestCards
    local idx = {}
    local function consider(c5)
        local s = score5(c5)
        if not best or R.compare(s, best) > 0 then best, bestCards = s, c5 end
    end
    -- every 5-subset
    for a = 1, n - 4 do for b = a + 1, n - 3 do for c = b + 1, n - 2 do for d = c + 1, n - 1 do for e = d + 1, n do
        idx[1], idx[2], idx[3], idx[4], idx[5] = a, b, c, d, e
        consider({ cards[a], cards[b], cards[c], cards[d], cards[e] })
    end end end end end
    return best, bestCards
end

--- A hand's name for the table: "Full house, Kings full of Sevens".
function R.describe(score)
    local cat = score[1]
    local name = R.CATEGORY[cat]
    local function rn(r) return RANKNAME[r] or tostring(r) end
    local function pl(r) return PLURAL[r] or (rn(r) .. "s") end
    if cat == 8 then return score[2] == 14 and "Royal flush" or ("Straight flush, " .. rn(score[2]) .. " high") end
    if cat == 7 then return "Four of a kind, " .. pl(score[2]) end
    if cat == 6 then return "Full house, " .. pl(score[2]) .. " full of " .. pl(score[3]) end
    if cat == 5 then return "Flush, " .. rn(score[2]) .. " high" end
    if cat == 4 then return "Straight, " .. rn(score[2]) .. " high" end
    if cat == 3 then return "Three of a kind, " .. pl(score[2]) end
    if cat == 2 then return "Two pair, " .. pl(score[2]) .. " and " .. pl(score[3]) end
    if cat == 1 then return "Pair of " .. pl(score[2]) end
    return "High card, " .. rn(score[2])
end

--- Side pots from what each seat put in this hand: contributions = { [seat] = chips }, live = { [seat] = true } (not
--- folded). Returns { { amount, eligible = { seats } } } from the main pot out; a pot nobody live can win (everyone in
--- it folded) goes to the live seats of the pot before it.
function R.sidePots(contrib, live)
    local levels = {}
    for s, c in pairs(contrib) do if c > 0 then levels[#levels + 1] = c end end
    table.sort(levels)
    local pots, prev = {}, 0
    local seen = {}
    for _, lv in ipairs(levels) do
        if lv > prev and not seen[lv] then
            seen[lv] = true
            local amount, elig = 0, {}
            for s, c in pairs(contrib) do
                if c > prev then amount = amount + math.min(c, lv) - prev end
                if c >= lv and live[s] then elig[#elig + 1] = s end
            end
            table.sort(elig)
            if #elig == 0 and #pots > 0 then
                pots[#pots].amount = pots[#pots].amount + amount
            else
                pots[#pots + 1] = { amount = amount, eligible = elig }
            end
            prev = lv
        end
    end
    -- a level made only by a folded player's smaller bet is no side pot: pots the same players can win are one pot
    -- (the eligible sets shrink as the levels rise, so equal sets are neighbours)
    local merged = {}
    for _, pot in ipairs(pots) do
        local last = merged[#merged]
        if last and table.concat(last.eligible, ",") == table.concat(pot.eligible, ",") then
            last.amount = last.amount + pot.amount
        else
            merged[#merged + 1] = pot
        end
    end
    return merged
end

-- ------------------------------------------------------------------------------------------------ roulette
R.REDS = {}
for _, n in ipairs({ 1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36 }) do R.REDS[n] = true end
R.WHEEL = { 0, 32, 15, 19, 4, 21, 2, 25, 17, 34, 6, 27, 13, 36, 11, 30, 8, 23, 10, 5, 24, 16, 33, 1, 20, 14, 31, 9, 22, 18,
            29, 7, 28, 12, 35, 3, 26 }

function R.rouColor(n)
    if n == 0 then return "green" end
    return R.REDS[n] and "red" or "black"
end

--- Every bet spot roulette takes: spot -> { pays, wins(n) }.
R.ROU_SPOTS = {}
for n = 0, 36 do
    R.ROU_SPOTS["n" .. n] = { pays = 35, label = tostring(n), wins = function(x) return x == n end }
end
for k = 1, 3 do
    R.ROU_SPOTS["doz" .. k] = { pays = 2, label = ({ "1st 12", "2nd 12", "3rd 12" })[k],
                                wins = function(x) return x >= 12 * (k - 1) + 1 and x <= 12 * k end }
    R.ROU_SPOTS["col" .. k] = { pays = 2, label = "Column " .. k, wins = function(x) return x > 0 and (x - k) % 3 == 0 end }
end
R.ROU_SPOTS.red = { pays = 1, label = "Red", wins = function(x) return R.REDS[x] == true end }
R.ROU_SPOTS.black = { pays = 1, label = "Black", wins = function(x) return x > 0 and not R.REDS[x] end }
R.ROU_SPOTS.odd = { pays = 1, label = "Odd", wins = function(x) return x > 0 and x % 2 == 1 end }
R.ROU_SPOTS.even = { pays = 1, label = "Even", wins = function(x) return x > 0 and x % 2 == 0 end }
R.ROU_SPOTS.low = { pays = 1, label = "1-18", wins = function(x) return x >= 1 and x <= 18 end }
R.ROU_SPOTS.high = { pays = 1, label = "19-36", wins = function(x) return x >= 19 and x <= 36 end }

--- What a bet of `amount` on `spot` returns when `n` comes up (stake included; 0 when lost).
function R.rouReturn(spot, amount, n)
    local b = R.rouBet(spot)
    if not b or not b.covers[n] then return 0 end
    return amount * (b.pays + 1)
end

-- Every roulette bet by its key: straight "n17", split "s17_20" (the lower number first), street "st13" (13-14-15),
-- corner "c17" (17, 18, 20, 21), six line "l13" (13 to 18), the trios "t012" and "t023", first four "f4" (0-3), and the
-- outside bets (dozens, columns, red/black, odd/even, low/high). Inside bets pay 36/n - 1 to 1 for n numbers.
local ROU_CACHE = {}
local function inside(key, nums, label)
    local covers = {}
    for _, n in ipairs(nums) do covers[n] = true end
    return { key = key, nums = nums, covers = covers, pays = 36 // #nums - 1, label = label, inside = true }
end
function R.rouBet(key)
    if type(key) ~= "string" or #key > 12 then return nil end
    local hit = ROU_CACHE[key]
    if hit ~= nil then return hit or nil end
    local b
    local s = R.ROU_SPOTS[key]
    if s then
        local nums, covers = {}, {}
        for n = 0, 36 do if s.wins(n) then nums[#nums + 1] = n; covers[n] = true end end
        b = { key = key, nums = nums, covers = covers, pays = s.pays, label = s.label, inside = key:sub(1, 1) == "n" }
    else
        local x, y = key:match("^s(%d+)_(%d+)$")
        local a1 = key:match("^st(%d+)$")
        local a2 = key:match("^c(%d+)$")
        local a3 = key:match("^l(%d+)$")
        if x then
            x, y = tonumber(x), tonumber(y)
            if (x >= 1 and y == x + 3 and y <= 36) or (x >= 1 and y == x + 1 and x % 3 ~= 0 and y <= 36)
                or (x == 0 and y >= 1 and y <= 3) then
                b = inside(key, { x, y }, ("Split %d/%d"):format(x, y))
                if key ~= ("s%d_%d"):format(x, y) then b = nil end          -- "s07_10" is no bet
            end
        elseif a1 then
            local a = tonumber(a1)
            if a % 3 == 1 and a >= 1 and a <= 34 and key == "st" .. a then
                b = inside(key, { a, a + 1, a + 2 }, ("Street %d-%d"):format(a, a + 2))
            end
        elseif a2 then
            local a = tonumber(a2)
            if a % 3 ~= 0 and a >= 1 and a <= 32 and key == "c" .. a then
                b = inside(key, { a, a + 1, a + 3, a + 4 }, ("Corner %d-%d"):format(a, a + 4))
            end
        elseif a3 then
            local a = tonumber(a3)
            if a % 3 == 1 and a >= 1 and a <= 31 and key == "l" .. a then
                b = inside(key, { a, a + 1, a + 2, a + 3, a + 4, a + 5 }, ("Line %d-%d"):format(a, a + 5))
            end
        elseif key == "t012" then b = inside(key, { 0, 1, 2 }, "Trio 0-1-2")
        elseif key == "t023" then b = inside(key, { 0, 2, 3 }, "Trio 0-2-3")
        elseif key == "f4" then b = inside(key, { 0, 1, 2, 3 }, "First four")
        end
    end
    ROU_CACHE[key] = b or false
    return b
end

-- ------------------------------------------------------------------------------------------------ craps
R.CRAPS_PLACE = { [4] = { 9, 5 }, [5] = { 7, 5 }, [6] = { 7, 6 }, [8] = { 7, 6 }, [9] = { 7, 5 }, [10] = { 9, 5 } }
R.CRAPS_ODDS = { [4] = { 2, 1 }, [5] = { 3, 2 }, [6] = { 6, 5 }, [8] = { 6, 5 }, [9] = { 3, 2 }, [10] = { 2, 1 } }
R.CRAPS_HARD = { [4] = 7, [6] = 9, [8] = 9, [10] = 7 }

--- Profit on `amount` at odds num:den (whole chips, rounded down).
function R.atOdds(amount, num, den) return math.floor(amount * num / den) end

--- Settle one roll for one player's bets.
--- bets: { pass, dontpass, odds, field, any7, anycraps, place = { [4..10] }, hard = { [4|6|8|10] } } (chips on each)
--- point: the point before the roll (nil: come-out). Returns: returned (chips back to the player: stakes kept that win
--- or push plus profits), lost (chips taken), keep (the bets that stay on the layout, a new table), events (labels).
function R.crapsSettle(bets, point, d1, d2)
    local sum = d1 + d2
    local hard = d1 == d2
    local keep = { pass = bets.pass or 0, dontpass = bets.dontpass or 0, odds = bets.odds or 0, field = 0, any7 = 0,
                   anycraps = 0, place = {}, hard = {} }
    for k, v in pairs(bets.place or {}) do keep.place[k] = v end
    for k, v in pairs(bets.hard or {}) do keep.hard[k] = v end
    local ret, lost, ev = 0, 0, {}
    local function win(label, stake, profit, stays)
        if stake <= 0 then return end
        if stays then ret = ret + profit else ret = ret + stake + profit end
        ev[#ev + 1] = { bet = label, result = "win", stake = stake, profit = profit }
    end
    local function lose(label, stake)
        if stake <= 0 then return end
        lost = lost + stake
        ev[#ev + 1] = { bet = label, result = "lose", stake = stake }
    end
    local function push(label, stake)
        if stake <= 0 then return end
        ret = ret + stake
        ev[#ev + 1] = { bet = label, result = "push", stake = stake }
    end
    -- one-roll bets
    local field = bets.field or 0
    if field > 0 then
        if sum == 2 then win("field", field, field * 2)
        elseif sum == 12 then win("field", field, field * 3)
        elseif sum == 3 or sum == 4 or sum == 9 or sum == 10 or sum == 11 then win("field", field, field)
        else lose("field", field) end
    end
    local a7 = bets.any7 or 0
    if a7 > 0 then if sum == 7 then win("any7", a7, a7 * 4) else lose("any7", a7) end end
    local ac = bets.anycraps or 0
    if ac > 0 then if sum == 2 or sum == 3 or sum == 12 then win("anycraps", ac, ac * 7) else lose("anycraps", ac) end end
    -- the line
    local newPoint = point
    if point == nil then
        if sum == 7 or sum == 11 then
            win("pass", keep.pass, keep.pass); keep.pass = 0
            lose("dontpass", keep.dontpass); keep.dontpass = 0
        elseif sum == 2 or sum == 3 or sum == 12 then
            lose("pass", keep.pass); keep.pass = 0
            if sum == 12 then push("dontpass", keep.dontpass) else win("dontpass", keep.dontpass, keep.dontpass) end
            keep.dontpass = 0
        else
            newPoint = sum
        end
        -- place and hard bets are off on the come-out
    else
        if sum == point then
            win("pass", keep.pass, keep.pass); keep.pass = 0
            local o = R.CRAPS_ODDS[point]
            win("odds", keep.odds, R.atOdds(keep.odds, o[1], o[2])); keep.odds = 0
            lose("dontpass", keep.dontpass); keep.dontpass = 0
            newPoint = nil
        elseif sum == 7 then
            lose("pass", keep.pass); keep.pass = 0
            lose("odds", keep.odds); keep.odds = 0
            win("dontpass", keep.dontpass, keep.dontpass); keep.dontpass = 0
            for n, v in pairs(keep.place) do lose("place" .. n, v); keep.place[n] = nil end
            for n, v in pairs(keep.hard) do lose("hard" .. n, v); keep.hard[n] = nil end
            newPoint = nil
        end
        if sum ~= 7 then
            local pv = keep.place[sum]
            if pv and pv > 0 then
                local o = R.CRAPS_PLACE[sum]
                win("place" .. sum, pv, R.atOdds(pv, o[1], o[2]), true)       -- a place bet stays up
            end
            local hv = keep.hard[sum]
            if hv and hv > 0 then
                if hard then win("hard" .. sum, hv, hv * R.CRAPS_HARD[sum], true)
                else lose("hard" .. sum, hv); keep.hard[sum] = nil end
            end
        end
    end
    return ret, lost, keep, ev, newPoint
end

-- ------------------------------------------------------------------------------------------------ chips
--- The chips that make an amount, biggest first: { { value, count } }.
function R.chipsOf(amount)
    local out = {}
    amount = math.max(0, math.floor(amount or 0))
    for _, v in ipairs(R.CHIPS) do
        local n = amount // v
        if n > 0 then
            out[#out + 1] = { v, n }
            amount = amount - n * v
        end
    end
    return out
end

function R.fmt(n)
    n = math.floor(n or 0)
    local s = tostring(math.abs(n))
    local out = s:reverse():gsub("(%d%d%d)", "%1,"):reverse():gsub("^,", "")
    return (n < 0 and "-" or "") .. out
end

return R
