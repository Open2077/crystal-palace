-- open77_ncart (shared): the stations' departure boards (written by tools/boards/build_world.py -- do not edit).
-- boards: a board's middle on what it hangs on, its turn (yaw, pitch, roll: its front its +y), its size; the strips' models;
-- the windows in a board's own frame (metres at size 1): u to a reader's right, z up, y out of the wall.
Ncart = Ncart or {}
Ncart.boardData = {
    strips = { [0] = "ncwe\\custom\\nc_board_d01_e7e4e5\\nc_board_d01_e7e4e5.mesh", [2] = "ncwe\\custom\\nc_board_d23_4b4bcd\\nc_board_d23_4b4bcd.mesh", [4] = "ncwe\\custom\\nc_board_d45_fb03bc\\nc_board_d45_fb03bc.mesh", [6] = "ncwe\\custom\\nc_board_d67_3214c5\\nc_board_d67_3214c5.mesh", [8] = "ncwe\\custom\\nc_board_d89_db3631\\nc_board_d89_db3631.mesh" },
    states = { a = "ncwe\\custom\\nc_board_state_a_68fd0f\\nc_board_state_a_68fd0f.mesh", b = "ncwe\\custom\\nc_board_state_b_f18ca3\\nc_board_state_b_f18ca3.mesh" },
    pitch = 0.2, spitch = 0.075, y = { park = 0.0095, digit = 0.052, state = 0.068 },
    rowZ = { 0.2, -0.2 }, digitU = { m10 = 0.27, m1 = 0.418, s10 = 0.602, s1 = 0.75 }, stateU = -0.215, stateDz = -0.11,
    boards = {
        { st = "C01", x = -1770.950, y = 1866.297, z = 22.430, yaw = 30.000, pitch = 0.000, roll = -0.000, k = 0.85 },
        { st = "C02", x = -1398.368, y = 1764.184, z = 20.490, yaw = 174.385, pitch = -22.831, roll = -0.652, k = 1 },
        { st = "C03", x = -1610.298, y = 1483.599, z = 20.657, yaw = 175.000, pitch = 0.000, roll = -0.000, k = 1 },
        { st = "C04", x = -1379.663, y = 1020.247, z = 30.299, yaw = 85.010, pitch = 0.000, roll = -0.000, k = 1 },
        { st = "C05", x = -525.899, y = 1117.396, z = 37.879, yaw = 55.000, pitch = 0.000, roll = -0.000, k = 1 },
        { st = "C06", x = -571.993, y = 187.275, z = 26.494, yaw = 55.000, pitch = -25.000, roll = 0.001, k = 1 },
        { st = "C07", x = -2068.441, y = 466.981, z = 10.407, yaw = 0.000, pitch = 0.000, roll = -0.000, k = 1 },
        { st = "C08", x = -1061.334, y = -1432.040, z = 33.828, yaw = 150.000, pitch = -23.000, roll = 0.001, k = 1 },
        { st = "C09", x = -1455.239, y = 467.945, z = 10.037, yaw = 178.924, pitch = -24.000, roll = -0.000, k = 1 },
        { st = "C10", x = -1337.981, y = -84.648, z = 0.130, yaw = 189.030, pitch = 0.000, roll = -0.000, k = 1 },
        { st = "C11", x = -2126.348, y = -676.422, z = 11.019, yaw = 270.000, pitch = -22.000, roll = -0.000, k = 1 },
        { st = "C12", x = -1571.968, y = -651.445, z = 9.851, yaw = 357.959, pitch = -22.001, roll = 0.000, k = 1 },
        { st = "C13", x = -1600.173, y = -1312.308, z = 51.169, yaw = 357.754, pitch = 0.000, roll = -0.000, k = 1 },
        { st = "C14", x = -1025.381, y = -349.314, z = 10.150, yaw = 54.850, pitch = 0.000, roll = -0.000, k = 1 },
        { st = "C15", x = 124.750, y = -1149.299, z = 35.776, yaw = 145.812, pitch = 0.000, roll = -0.000, k = 1 },
        { st = "C15", x = 139.631, y = -1168.139, z = 34.690, yaw = 145.000, pitch = 0.000, roll = -0.000, k = 1 },
        { st = "C16", x = -1457.602, y = 1180.754, z = 48.870, yaw = 303.870, pitch = 0.000, roll = -0.000, k = 0.72 },
        { st = "C16", x = -1442.245, y = 1196.647, z = 25.360, yaw = 35.000, pitch = 0.000, roll = -0.000, k = 1 },
        { st = "C17", x = -135.016, y = 124.426, z = 16.604, yaw = 325.000, pitch = -20.000, roll = 0.000, k = 1 },
        { st = "C18", x = -1373.014, y = -647.671, z = 9.028, yaw = 268.014, pitch = 0.000, roll = -0.000, k = 1 },
        { st = "C19", x = -1536.711, y = -1952.101, z = 66.000, yaw = 67.017, pitch = 0.000, roll = -0.000, k = 0.88 },
    },
}
