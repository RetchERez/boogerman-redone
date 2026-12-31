-- Preview only. Sample the pickup already in sprite VRAM into the HUD tiles.
local preview_vram = emu.memType.snesVideoRam
local preview_tiles = {0, 0, 1, 0, 2}
local preview_normal = {[0] = 0, [3] = 1, [12] = 2, [15] = 3}
local preview_bonus = {[0] = 0, [3] = 3, [12] = 2, [15] = 1}

local function preview_pixel(x, y)
    local source = 0x0980 + (x // 8) * 32 + (y // 8) * 512
    local position = (y % 8) * 2
    local shift = 7 - (x % 8)
    local value = 0
    for plane = 0, 3 do
        local address = source + position + (plane // 2) * 16 + (plane % 2)
        value = value | (((emu.read(address, preview_vram) >> shift) & 1) << plane)
    end
    return value
end

emu.addEventCallback(function()
    if frame < 1510 or word(0x12FE) & 1 == 0 then return end
    for index = 0, 4 do
        local variant = preview_tiles[index + 1]
        for row = 0, 7 do
            local edges, fill = 0, 0
            for column = 0, 7 do
                local color = 0
                if variant ~= 0 and row < 7 and column < 7 then
                    local x = ((2 * column + 1) * 16) // 14
                    local y = ((2 * row + 1) * 16) // 14
                    local sample = preview_pixel(x, y)
                    local palette = variant == 2 and preview_bonus or preview_normal
                    color = palette[sample] or 0
                end
                if variant == 2 and row == 1 and column == 7 then color = 2 end
                edges = (edges << 1) | (color & 1)
                fill = (fill << 1) | (color >> 1)
            end
            local destination = 0xC750 + 16 * index + row * 2
            emu.write(destination, edges, preview_vram)
            emu.write(destination + 1, fill, preview_vram)
        end
    end
end, emu.eventType.endFrame)
