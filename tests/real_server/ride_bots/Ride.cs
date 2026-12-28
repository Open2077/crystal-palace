using System.Buffers.Binary;
using System.Collections.Concurrent;
using System.Diagnostics;
using System.Globalization;
using System.Net;
using System.Numerics;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.Json;
using Open77.Protocol.Contracts;
using Open77.Protocol.Wire;
using Open77.Server.Core.Networking;
using Open77.Replication.LoadTest;

namespace Open77.Bots;

/// <summary>A body that stands where the driver puts it.</summary>
internal sealed class Puppet(Random random) : BotBehaviour(Gait.Idle, random)
{
    public Action<Vector3>? Placed;
    public override string Activity => "puppet";
    protected override void Advance(float dt) { }
    public override Vector3 Place(Vector3 p) { X = p.X; Y = p.Y; Z = p.Z; Placed?.Invoke(p); return p; }
    public void Put(float x, float y, float z, float yaw) { X = x; Y = y; Z = z; Yaw = Wrap(yaw); }
}

/// <summary>
/// ride-bots HOST:PORT COUNT -- COUNT players join; stdin moves them, stdout tells what the server sends them, one JSON a line.
/// in:  {"bot":0,"op":"event","name":"x:y","json":"[...]"}  {"bot":0,"op":"pose","x":0,"y":0,"z":0,"yaw":0}  {"op":"stop"}
/// out: {"bot":0,"ev":"welcome","player":1} {"bot":0,"ev":"alive"} {"bot":0,"ev":"net","name":"..","json":"[..]"}
///      {"bot":0,"ev":"place","x":0,"y":0,"z":0} {"bot":0,"ev":"bucket","bucket":77} {"bot":0,"ev":"closed","why":".."}
/// </summary>
internal static class RideProgram
{
    private static readonly ConcurrentQueue<JsonElement> Commands = new();
    private static readonly Dictionary<uint, BotClient> ByConnection = [];
    private static readonly HashSet<uint> Lanes = [];
    private static readonly List<uint> Gone = [];
    private static IntPtr _sockets;
    private static readonly StreamWriter Out = new(Console.OpenStandardOutput(), new UTF8Encoding(false)) { AutoFlush = true };

    private static void Say(object o) => Out.WriteLine(JsonSerializer.Serialize(o));

    private sealed class Transport : IBotTransport
    {
        public int Send(uint connection, byte[] frame, bool reliable, ushort lane)
        {
            if (connection == 0) return 2;
            if (reliable) return NativePeer.Send(_sockets, connection, frame, (uint)frame.Length, NativePeer.Reliable, IntPtr.Zero);
            return lane != 0 && Lanes.Contains(connection)
                ? NativePeer.SendOwned(_sockets, connection, frame, NativePeer.Unreliable, lane)
                : NativePeer.Send(_sockets, connection, frame, (uint)frame.Length, NativePeer.Unreliable, IntPtr.Zero);
        }
    }

    private static void OnStatus(IntPtr status)
    {
        var connection = unchecked((uint)Marshal.ReadInt32(status));
        var stateOffset = OperatingSystem.IsWindows() ? 184 : 180;
        var state = Marshal.ReadInt32(status, stateOffset);
        if (!ByConnection.TryGetValue(connection, out var bot)) return;
        if (state == 3)
        {
            if (NativePeer.ConfigureLanes(_sockets, connection, 3, [0, 1, 0], [4, 4, 1]) == NativePeer.Ok) Lanes.Add(connection);
        }
        else if (state is 4 or 5)
        {
            var why = Marshal.PtrToStringAnsi(IntPtr.Add(status, stateOffset + 8), 128)?.TrimEnd('\0');
            bot.Close($"{state}:{Marshal.ReadInt32(status, stateOffset + 4)}:{why}");
            Gone.Add(connection);
            Say(new { bot = bot.Index, ev = "closed", why = bot.CloseReason });
        }
    }

    public static int Main(string[] args)
    {
        var at = IPEndPoint.Parse(args[0]);
        var count = int.Parse(args[1], CultureInfo.InvariantCulture);
        new Thread(() =>
        {
            while (Console.In.ReadLine() is { } line)
            {
                if (line.Length == 0) continue;
                try { Commands.Enqueue(JsonDocument.Parse(line).RootElement.Clone()); }
                catch (JsonException e) { Say(new { ev = "badline", why = e.Message }); }
            }
            Commands.Enqueue(JsonDocument.Parse("{\"op\":\"stop\"}").RootElement.Clone());
        }) { IsBackground = true }.Start();
        var error = new StringBuilder(1024);
        if (!NativePeer.Init(IntPtr.Zero, error)) throw new InvalidOperationException($"GNS: {error}");
        _sockets = NativePeer.Sockets();
        var group = NativePeer.CreatePollGroup(_sockets);
        NativePeer.StatusCallback callback = OnStatus;
        var option = new NativePeer.ConfigValue { Value = 201, DataType = 5, Data = Marshal.GetFunctionPointerForDelegate(callback).ToInt64() };
        var traffic = new BotTraffic();
        var mirror = new PresentationMirror((member, name, json) => ((BotClient)member.Owner!).SendNetEvent(name, json), _ => { }, "ride");
        var transport = new Transport();
        var bots = new List<BotClient>();
        for (var i = 0; i < count; i++)
        {
            var index = i;
            var puppet = new Puppet(new Random(77 + i)) { Placed = p => Say(new { bot = index, ev = "place", x = p.X, y = p.Y, z = p.Z }) };
            var bot = new BotClient(i, $"rider-{i + 1}", Guid.NewGuid(), Gait.Idle, puppet, null, transport, traffic);
            bot.Look = mirror.Add(bot.Name, bot);
            bots.Add(bot);
        }
        var buffer = new IntPtr[256];
        var packet = new byte[ProtocolConstants.HeaderSize + ProtocolConstants.MaximumPayloadSize];
        var clock = Stopwatch.StartNew();
        var welcomed = new bool[count];
        var alive = new bool[count];
        var next = 0;
        var stop = false;
        while (!stop)
        {
            NativePeer.RunCallbacks(_sockets);
            foreach (var handle in Gone) { NativePeer.Close(_sockets, handle, 0, "closed_by_peer", false); ByConnection.Remove(handle); }
            Gone.Clear();
            if (next < count && clock.Elapsed.TotalSeconds >= next * 0.5)
            {
                var bot = bots[next++];
                var address = new NativePeer.Address { Ip = at.Address.MapToIPv6().GetAddressBytes(), Port = checked((ushort)at.Port) };
                var connection = NativePeer.Connect(_sockets, ref address, 1, ref option);
                bot.ConnectedAt = Stopwatch.GetTimestamp();
                if (connection == 0 || !NativePeer.SetPollGroup(_sockets, connection, group)) { Say(new { bot = bot.Index, ev = "closed", why = "connect" }); continue; }
                bot.Connection = connection;
                bot.Phase = BotPhase.Connecting;
                ByConnection[connection] = bot;
            }
            while (Commands.TryDequeue(out var c))
            {
                var op = c.GetProperty("op").GetString();
                if (op == "stop") { stop = true; break; }
                var bot = bots[c.GetProperty("bot").GetInt32()];
                if (op == "pose") ((Puppet)bot.Behaviour!).Put(c.GetProperty("x").GetSingle(), c.GetProperty("y").GetSingle(), c.GetProperty("z").GetSingle(), c.GetProperty("yaw").GetSingle());
                else if (op == "leave") bot.Leave();
                else if (op == "event") bot.SendNetEvent(c.GetProperty("name").GetString()!, c.GetProperty("json").GetString()!);
            }
            for (var batch = 0; batch < 64; batch++)
            {
                var n = NativePeer.ReceiveOnPollGroup(_sockets, group, buffer, buffer.Length);
                if (n <= 0) break;
                var receipt = Stopwatch.GetTimestamp();
                for (var i = 0; i < n; i++)
                {
                    try { Receive(buffer[i], receipt, packet, mirror); }
                    finally { NativePeer.Release(buffer[i]); buffer[i] = IntPtr.Zero; }
                }
                if (n < buffer.Length) break;
            }
            mirror.Tick(clock.Elapsed);
            var now = Stopwatch.GetTimestamp();
            foreach (var bot in bots)
            {
                bot.Tick(now);
                if (!welcomed[bot.Index] && bot.Phase == BotPhase.Welcomed) { welcomed[bot.Index] = true; Say(new { bot = bot.Index, ev = "welcome", player = bot.PlayerId }); }
                if (!alive[bot.Index] && bot.Alive && bot.Bound) { alive[bot.Index] = true; Say(new { bot = bot.Index, ev = "alive" }); }
                if (bot.Phase == BotPhase.Closed && bot.Connection != 0 && ByConnection.Remove(bot.Connection)) NativePeer.Close(_sockets, bot.Connection, 1000, bot.CloseReason ?? "stopped", true);
            }
            Thread.Sleep(1);
        }
        foreach (var handle in ByConnection.Keys) NativePeer.Close(_sockets, handle, 1000, "ride_stopped", true);
        var until = Stopwatch.GetTimestamp() + Stopwatch.Frequency / 2;
        while (Stopwatch.GetTimestamp() < until) { NativePeer.RunCallbacks(_sockets); Thread.Sleep(5); }
        GC.KeepAlive(callback);
        return 0;
    }

    private static void Receive(IntPtr message, long receipt, byte[] packet, PresentationMirror mirror)
    {
        var data = Marshal.ReadIntPtr(message, 0);
        var size = Marshal.ReadInt32(message, 8);
        var connection = unchecked((uint)Marshal.ReadInt32(message, 12));
        if (size < ProtocolConstants.HeaderSize || size > packet.Length || data == IntPtr.Zero || !ByConnection.TryGetValue(connection, out var bot)) return;
        var kind = (MessageKind)BinaryPrimitives.ReverseEndianness(unchecked((ushort)Marshal.ReadInt16(data, 8)));
        if (kind is MessageKind.TimedObserverBatch) return;
        Marshal.Copy(data, packet, 0, size);
        var span = packet.AsSpan(0, size);
        if (kind == MessageKind.NetEvent && PacketCodec.TryDecodeNetEvent(span[ProtocolConstants.HeaderSize..], out var e) && e is not null &&
            !e.Name.StartsWith("open77:appearance", StringComparison.Ordinal) && !e.Name.StartsWith("open77:wardrobe", StringComparison.Ordinal))
            Say(new { bot = bot.Index, ev = "net", source = e.Source, name = e.Name, json = e.Json });
        if (kind == MessageKind.RoutingBucketChanged) Say(new { bot = bot.Index, ev = "bucket", bytes = Convert.ToHexString(span[ProtocolConstants.HeaderSize..]) });
        bot.OnFrame(kind, span, receipt, mirror);
    }
}
