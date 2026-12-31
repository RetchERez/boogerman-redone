-- Apply an exact PAL pad sequence captured from an input-only run.
local input = assert(io.open(FROZEN_CONTROLS, 'rb'))
local masks = input:read('*all')
input:close()
local buttons = {'up', 'down', 'left', 'right', 'A', 'B', 'C', 'start'}
local first_frame = FIRST_FRAME

local function frozen_input()
    local index = gens.framecount() - first_frame + 1
    if index < 1 then return end
    if index == 1 and movie.playing() then movie.stop() end
    local mask = assert(masks:byte(index), 'Missing recorded PAL input')
    local values = {}
    for bit, key in ipairs(buttons) do
        values[key] = mask % 2 == 0
        mask = math.floor(mask / 2)
    end
    joypad.set(1, values)
end
