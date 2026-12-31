local out = assert(io.open('DEBUG_TRACE_PATH', 'w'))
local function log(text)
    out:write(text .. '\n')
    out:flush()
end

for name, value in pairs(emu.getregisters()) do
    log(string.format('REGISTER,%s,%s', name, tostring(value)))
end

local function registers()
    return string.format('PC=%06X A0=%06X A4=%06X D0=%04X',
        emu.getregister('M68K PC'), emu.getregister('M68K A0'),
        emu.getregister('M68K A4'), emu.getregister('M68K D0'))
end

local function watch(name, address, callback)
    local ok, result = pcall(callback, function()
        log(string.format('%s,%d,%06X,%04X,%s', name, emu.framecount(), address,
            memory.read_u16_be(0xFF1A3E, 'System Bus'), registers()))
    end, address, name, 'System Bus')
    log(string.format('WATCH,%s,%s,%s', name, tostring(ok), tostring(result)))
end

watch('HP_WRITE', 0xFF1A3E, event.onmemorywrite)
for _, pc in ipairs({0x0036E4, 0x003734, 0x003780, 0x00A058}) do
    watch(string.format('EXEC_%06X', pc), pc, event.onmemoryexecute)
end

local previous = -1
for frame = 0, 2199 do
    local buttons = {}
    if frame >= 740 and frame < 1020 then
        buttons.Left = frame < 778
        buttons.Start = frame % 60 < 3
        buttons.C = frame % 60 >= 25 and frame % 60 < 28
        buttons.Down = frame % 60 >= 45 and frame % 60 < 48
    elseif frame >= 1020 and frame < 1340 then
        buttons.Start = frame % 68 < 3
        buttons.C = frame % 68 >= 30 and frame % 68 < 33
    elseif frame >= 1380 then
        buttons.Right = frame % 180 < 125
        buttons.Left = frame % 180 >= 155
        buttons.C = frame % 88 < 10
    end
    joypad.set(buttons, 1)
    emu.frameadvance()
    local hp = memory.read_u16_be(0xFF1A3E, 'System Bus')
    if hp ~= previous then
        log(string.format('FRAME,%d,%04X', emu.framecount(), hp))
        previous = hp
    end
end

log('DONE')
out:close()
client.exit()
