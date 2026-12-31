-- Private check that the native cape tiles can be displayed as HUD sprites.
-- The normal frame still runs the unmodified OAM transfer.
local mem = emu.memType.snesMemory
local seen = false
local function word(address)
    return emu.read(address, mem) + 256 * emu.read(address + 1, mem)
end

emu.addMemoryCallback(function()
    if frame < 1520 or word(0x0230) ~= 1 or (word(0x12FE) & 1) == 0 then return end
    local hp = word(0x0EF8)
    if hp < 1 or hp > 5 then return end
    for slot = 123, 127 do
        if emu.read(0x046E + 4 * slot + 1, mem) ~= 0xF0 then return end
    end
    for index = 0, hp - 1 do
        local slot = 123 + index
        local at = 0x046E + 4 * slot
        local x = 96 + index * 17
        if index == 4 then x = x + 4 end
        emu.write(at, x, mem)
        emu.write(at + 1, 9, mem)
        emu.write(at + 2, 0x4C, mem)
        emu.write(at + 3, 0x38, mem)
        local high = 0x066E + (slot // 4)
        local shift = (slot % 4) * 2
        local flags = emu.read(high, mem) & ~(3 << shift)
        emu.write(high, flags | (2 << shift), mem)
    end
    if not seen then
        seen = true
        print(string.format('NATIVE_CAPE_OAM,%d,%d', frame, hp))
    end
end, emu.callbackType.exec, 0xC08191, 0xC08191, emu.cpuType.snes, mem)
