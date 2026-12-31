-- Rebase input at an observed room-clock reset in a private PAL run.
local control_file = assert(io.open(RAW_CONTROLS, 'rb'))
local recorded = control_file:read('*all')
control_file:close()
local anchors = dofile(ROOM_ANCHORS)
local tick_path = TICK_CONTROLS
local tick_controls = tick_path and dofile(tick_path)
local room_log = assert(io.open(ROOM_LOG, 'w'))
room_log:write('frame,level,reference_frame\n')
local input_log = assert(io.open(INPUT_LOG, 'w'))
input_log:write('frame,mask\n')
local buttons = {'up', 'down', 'left', 'right', 'A', 'B', 'C', 'start'}
local room = 1
local preceding_level = 0
local preceding_tick = 0
local reference_frame
local tick_subframe = 1
local detached = false

local function set_input(mask)
    if detached then
        local frame = gens.framecount()
        input_log:write(string.format('%d,%d\n', frame, mask))
        if frame % 256 == 0 then input_log:flush() end
    end
    local values = {}
    for index, key in ipairs(buttons) do
        values[key] = mask % 2 == 0
        mask = math.floor(mask / 2)
    end
    joypad.set(1, values)
end

local function room_input()
    local level = memory.readword(0xFF0254)
    local tick = memory.readword(0xFF0286)
    local prior = preceding_tick
    preceding_tick = tick
    tick_subframe = tick == prior and tick_subframe + 1 or 1
    if not anchors[room] then
        if detached then set_input(255) end
        return
    end
    if level ~= preceding_level then
        if reference_frame then room = room + 1 end
        preceding_level = level
        reference_frame = nil
    end
    local anchor = anchors[room]
    if not anchor or level ~= anchor[1] then
        if detached then set_input(255) end
        return
    end
    if not reference_frame and tick < 3 and prior > 3 then
        if room == 1 and movie.playing() then
            movie.stop()
            detached = true
        end
        reference_frame = anchor[2] + (room == 1 and 1 or ROOM_BIAS)
        room_log:write(string.format('%d,%d,%d\n', gens.framecount(), level, reference_frame))
        room_log:flush()
    end
    local mask = 255
    if reference_frame then
        reference_frame = reference_frame + 1
        mask = recorded:byte(reference_frame) or 255
        if tick_controls and room >= 3 then
            local subframes = tick_controls[room][tick]
            if subframes then mask = subframes[math.min(tick_subframe, #subframes)] end
        end
    end
    set_input(mask)
end

local function close_room_inputs()
    input_log:close()
    room_log:close()
end

