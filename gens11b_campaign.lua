-- Read-only campaign telemetry for the published, from-power-on input movie.
local output = assert(io.open(OUTPUT_CSV, 'w'))
output:write('frame,level,hp,tries,recovery,mucus,gas,plungers,playing,game_tick,boss_slot_hp\n')
local pending_events
local pickup_log
if TRACE_PICKUP_ART then
    pickup_log = assert(io.open(OUTPUT_PICKUP_ART, 'w'))
    pickup_log:write('frame,level,actor,continuation,anim,slot,tile,size\n')
    local seen = {}
    memory.registerexec(0x4956, function()
        local slot = memory.getregister('a0') % 0x1000000
        local tile = memory.readword(slot + 0x18CE)
        local pattern = tile % 2048
        if pattern ~= 0x5EA and (pattern < 0x794 or pattern > 0x79C) then return end
        local actor = memory.getregister('a4') % 0x1000000
        local continuation = memory.readlong(actor + 4)
        local anim = memory.readlong(actor + 0x48)
        local key = table.concat({actor, continuation, anim, tile}, ',')
        if seen[key] then return end
        seen[key] = true
        pickup_log:write(string.format('%d,%d,%06X,%06X,%06X,%06X,%04X,%02X\n', gens.framecount(),
            memory.readword(0xFF0254), actor, continuation, anim, slot, tile, memory.readbyte(slot + 0x196F)))
        pickup_log:flush()
    end)
end
if TRACE_WRITERS then
    pending_events = assert(io.open(OUTPUT_WRITERS, 'w'))
    pending_events:write('frame,level,site,address,size,value\n')
    local function write(address, size)
        local value = size == 1 and memory.readbyte(address) or memory.readword(address)
        pending_events:write(string.format('%d,%d,%06X,%06X,%d,%d\n', gens.framecount(),
            memory.readword(0xFF0254), memory.getregister('pc'), address, size, value))
    end
    memory.registerwrite(0xFF1A3E, 2, write)
    memory.registerwrite(0xFF1A96, 2, write)
end
gens.speedmode('maximum')
while gens.framecount() < LAST_FRAME do
    if CAPTURE_FINAL and gens.framecount() == LAST_FRAME - 1 then gens.speedmode('nothrottle') end
    gens.frameadvance()
    output:write(string.format('%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d\n', gens.framecount(),
        memory.readword(0xFF0254), memory.readword(0xFF1A3E), memory.readbyte(0xFF022E),
        memory.readword(0xFF0248), memory.readbyte(0xFF023C), memory.readbyte(0xFF023E),
        memory.readbyte(0xFF0232), movie.playing() and 1 or 0, memory.readword(0xFF0286),
        memory.readword(0xFF1A96)))
    if gens.framecount() % 512 == 0 then output:flush() end
end
if CAPTURE_FINAL then
    local image = assert(io.open(OUTPUT_GD, 'wb'))
    image:write(gui.gdscreenshot())
    image:close()
end
if CAPTURE_VRAM then
    local ok, failure = pcall(function()
        if type(memory.readVRAMbyterange) ~= 'function' then
            savestate.save(9, 'quiet')
            return
        end
        local snapshot = assert(io.open(OUTPUT_VRAM, 'wb'))
        for address = 0, 65280, 256 do
            snapshot:write(string.char(unpack(memory.readVRAMbyterange(address, 256))))
        end
        snapshot:close()
    end)
    if not ok then
        local diagnostic = assert(io.open(OUTPUT_VRAM .. '.error', 'w'))
        diagnostic:write(tostring(failure))
        diagnostic:close()
    end
end
output:close()
if pending_events then pending_events:close() end
if pickup_log then pickup_log:close() end
local finished = assert(io.open(OUTPUT_DONE, 'w'))
finished:write('DONE\n')
finished:close()
gens.pause()
