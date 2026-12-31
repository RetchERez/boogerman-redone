local frame = 0
local symbols = {PASSWORD_STEPS}
local probe_ant = ANT_ATTACK_PROBE
local probe_ammo = ANT_AMMO_PROBE
local probe_ant_reaction = ANT_REACTION_PROBE
local probe_credits = CREDITS_PROBE
local credit_player_fixture = CREDITS_PLAYER_FIXTURE
local credits_game_rate = CREDITS_GAME_RATE
local heart_pickup_trial = HEART_PICKUP_TRIAL
local heart_pickup_assist = HEART_PICKUP_ASSIST
local heart_pickup_showcase = HEART_PICKUP_SHOWCASE
local heart_pickup_start_hp = HEART_PICKUP_START_HP
local probe_debug = DEBUG_ENDING_PROBE
local inputs = {}
local next_input = 1400
for index, increments in ipairs(symbols) do
    for _ = 1, increments do
        inputs[next_input] = 'up'
        next_input = next_input + 14
    end
    if index < #symbols then
        inputs[next_input] = 'right'
        next_input = next_input + 24
    end
end
local submit = next_input + 45
inputs[submit] = 'start'
local mem = emu.memType.snesMemory
local last_encounter = ''
local staged_final_boss = false
local health_fixture_applied = false
local boss_win_frame
local last_ending_mode
local pickup_actor_frame
local pickup_actor_slot
local pickup_screenshot_frame
local pickup_collected_frame
local first_ant_emergence
local debug_buttons = {'up', 'down', 'left', 'right', 'left', 'left', 'left'}
local function word(address)
    return emu.read(address, mem) + 256 * emu.read(address + 1, mem)
end
local function write_word(address, value)
    emu.write(address, value & 0xFF, mem)
    emu.write(address + 1, (value >> 8) & 0xFF, mem)
end

local function hud_cells(offset)
    local vram = emu.memType.snesVideoRam
    local first = (word(0x1309) + offset) * 2
    local cells = {}
    for index = 0, 5 do
        local address = first + index * 2
        cells[#cells + 1] = string.format('%04X', emu.read(address, vram) + 256 * emu.read(address + 1, vram))
    end
    return table.concat(cells, ',')
end

emu.addMemoryCallback(function(address, value)
    if frame < submit or address % 2 ~= 0 then return end
    local cpu = emu.getState()
    if probe_credits and address == 0x0EFA and cpu['cpu.k'] == 0xC2 and cpu['cpu.pc'] == 0x001F then
        staged_final_boss = true
    end
    if probe_credits and address == 0x0EFA and health_fixture_applied and value == 0
        and word(address) == 1 then
        print('CREDITS_PROBE_BOSS_ZERO,' .. frame)
    end
    print(string.format('ACTOR_HP_WRITE,%d,%04X,%04X,%02X,%02X:%04X,X=%04X,Y=%04X,A=%04X',
        frame, address, word(address), value, cpu['cpu.k'], cpu['cpu.pc'],
        cpu['cpu.x'], cpu['cpu.y'], cpu['cpu.a']))
end, emu.callbackType.write, 0x0EF8, 0x0F1F, emu.cpuType.snes, mem)

if probe_ammo then
    emu.addMemoryCallback(function(address, value)
        if frame < submit or address % 2 ~= 0 then return end
        local state = emu.getState()
        print(string.format('ANT_AMMO_WRITE,%d,%04X,%04X,%02X,%02X:%04X,%04X,%04X',
            frame, address, word(address), value, state['cpu.k'], state['cpu.pc'],
            word(0x0EF8), word(0x0238)))
    end, emu.callbackType.write, 0x0224, 0x0227, emu.cpuType.snes, mem)

    local function contact_event(site, address)
        emu.addMemoryCallback(function()
            if frame < submit then return end
            if site == 'body_emergence' and not first_ant_emergence then
                first_ant_emergence = frame
            end
            local actor = emu.getState()['cpu.x']
            print(string.format('ANT_CONTACT,%d,%s,%04X,%d,%d,%d,%d,%d,%d,%d,%d,%d',
                frame, site, actor, word(0x0CC8), word(0x0CF0),
                word(0x0CC8 + actor), word(0x0CF0 + actor), word(0x0EF8), word(0x0EFA),
                word(0x0238), word(0x0224), word(0x0226)))
        end, emu.callbackType.exec, address, address, emu.cpuType.snes, mem)
    end
    contact_event('body_idle_before', 0xC1E46B)
    contact_event('body_idle_after', 0xC1E474)
    contact_event('body_emergence', 0xC1E4FB)
    contact_event('body_rise_before', 0xC1E514)
    contact_event('body_rise_after', 0xC1E51D)
    contact_event('body_attack_before', 0xC1E61F)
    contact_event('body_attack_after', 0xC1E628)
    contact_event('body_recoil_before', 0xC1E672)
    contact_event('body_recoil_after', 0xC1E67B)
    contact_event('gas_actor_before', 0xC1F88A)
    contact_event('gas_actor_after', 0xC1F899)
    contact_event('plain_actor_before', 0xC1F91D)
    contact_event('plain_actor_after', 0xC1F926)
    contact_event('mucus_actor_before', 0xC1F978)
    contact_event('mucus_actor_after', 0xC1F987)
end

if heart_pickup_trial then
    local pickup_art_seen = false
    local object_select
    emu.addMemoryCallback(function(_, value)
        object_select = value
    end, emu.callbackType.write, 0x2101, 0x2101, emu.cpuType.snes, mem)
    emu.addMemoryCallback(function()
        if frame < submit or pickup_art_seen then return end
        pickup_art_seen = true
        local slot = emu.getState()['cpu.x']
        local at = 0x068E + 2 * word(0x1060 + slot)
        local vram = emu.memType.snesVideoRam
        local digest = 2166136261
        for _, start in ipairs({0x29C0, 0x2BC0}) do
            for index = 0, 63 do
                digest = ((digest ~ emu.read(start + index, vram)) * 16777619) & 0xFFFFFFFF
            end
        end
        print(string.format('HEALTH_PICKUP_ART,%d,%04X,%04X,%04X,%04X,%04X,%08X', frame, slot,
            word(at), word(at + 2), word(at + 4), word(at + 6), digest))
        if object_select then
            print(string.format('HEALTH_PICKUP_OBSEL,%02X', object_select))
        end
        local cgram = emu.memType.snesCgRam
        local colors = {}
        for _, index in ipairs({3, 7, 11, 12, 15}) do
            local addr = (128 + index) * 2
            colors[#colors + 1] = string.format('%04X', emu.read(addr, cgram) + 256 * emu.read(addr + 1, cgram))
        end
        print('HEALTH_PICKUP_PALETTE,' .. table.concat(colors, ','))
    end, emu.callbackType.exec, 0xC18A11, 0xC18A11, emu.cpuType.snes, mem)
    emu.addMemoryCallback(function()
        if frame < submit or pickup_actor_frame then return end
        local slot = emu.getState()['cpu.x']
        pickup_actor_frame = frame
        pickup_actor_slot = slot
        print(string.format('HEALTH_PICKUP_ACTOR,%d,%04X,%d,%d', frame, slot,
            word(0x0CC8 + slot), word(0x0CF0 + slot)))
    end, emu.callbackType.exec, 0xC18979, 0xC18979, emu.cpuType.snes, mem)
    emu.addMemoryCallback(function()
        if frame < submit then return end
        pickup_collected_frame = frame
        print(string.format('HEALTH_PICKUP_COLLECTED,%d,%d', frame, word(0x0EF8)))
    end, emu.callbackType.exec, 0xC189F9, 0xC189F9, emu.cpuType.snes, mem)
    if heart_pickup_assist then
        local bounds_assisted = false
        emu.addMemoryCallback(function()
            if bounds_assisted or not pickup_actor_frame or frame < pickup_actor_frame + 26 then return end
            local slot = emu.getState()['cpu.x']
            if slot ~= pickup_actor_slot then return end
            for _, address in ipairs({0x0E08, 0x0E30, 0x0DB8, 0x0DE0}) do
                write_word(address, word(address + slot))
            end
            if heart_pickup_start_hp > 0 then
                write_word(0x0EF8, heart_pickup_start_hp)
                print(string.format('HEALTH_PICKUP_HP_FIXTURE,%d,%d', frame, heart_pickup_start_hp))
            end
            bounds_assisted = true
            print('HEALTH_PICKUP_CONTACT_FIXTURE,' .. frame)
        end, emu.callbackType.exec, 0xC18999, 0xC18999, emu.cpuType.snes, mem)
    end
end

if probe_credits then
    for _, address in ipairs({0xC04ECF, 0xC02A08, 0xC02C9F, 0xC14591, 0xC14454, 0xC15508, 0xC157A8}) do
        emu.addMemoryCallback(function()
            if boss_win_frame then
                print(string.format('CREDITS_ENTRY,%d,%06X,%04X,%04X,%04X,%04X', frame, address,
                    word(0x0248), word(0x024A), word(0x0230), word(0x12FE)))
            end
        end, emu.callbackType.exec, address, address, emu.cpuType.snes, mem)
    end
    emu.addMemoryCallback(function()
        local slot = emu.getState()['cpu.x']
        print(string.format('CREDITS_PROBE_FINAL_GATE,%d,%04X,%04X', frame, slot, word(0x0CC8 + slot)))
    end, emu.callbackType.exec, 0xC202B0, 0xC202B0, emu.cpuType.snes, mem)
    emu.addMemoryCallback(function()
        if not boss_win_frame then
            boss_win_frame = frame
            print('CREDITS_PROBE_WIN_BRANCH,' .. frame)
        end
    end, emu.callbackType.exec, 0xC202B8, 0xC202B8, emu.cpuType.snes, mem)
end

emu.addEventCallback(function()
    local buttons = {}
    if frame >= 930 and frame < 945 then buttons.right = true end
    if frame >= 1050 and frame < 1065 then buttons.down = true end
    for offset = 0, 4 do
        local input = inputs[frame - offset]
        if input then buttons[input] = true end
    end
    if heart_pickup_assist and pickup_actor_frame then
        -- Position fixtures use no controller buttons after finding the actor.
    elseif heart_pickup_trial and frame >= submit + 490 then
        local elapsed = frame - submit - 490
        buttons.right = true
        buttons.b = elapsed % 42 < 14
        buttons.y = elapsed % 25 < 5
    elseif probe_ammo then
        local elapsed = frame - submit
        if elapsed >= 490 and elapsed < 497 then buttons.left = true end
        if elapsed >= 520 and elapsed < 2580 then
            local phase = (elapsed - 520) % 54
            buttons.y = phase < 6
            buttons.a = phase >= 26 and phase < 32
        elseif elapsed >= 2610 and elapsed < 2670 then
            buttons.right = true
            buttons.b = (elapsed - 2610) % 35 < 8
        end
    elseif probe_ant then
        if frame >= submit + 510 and frame < submit + 534 then buttons.right = true end
        if frame >= submit + 545 and (frame - submit - 545) % 28 < 5 then buttons.y = true end
    elseif probe_debug and frame >= submit + 490 then
        local elapsed = frame - submit - 490
        local command = debug_buttons[1 + elapsed // 22]
        if command and elapsed % 22 < 6 then buttons[command] = true end
    elseif probe_credits and frame >= submit + 490 then
        local elapsed = (frame - submit - 490) * 60 // credits_game_rate
        if boss_win_frame then
            local after = (frame - boss_win_frame) * 60 // credits_game_rate
            if after >= 1400 and after < 4700 then
                buttons.right = after % 120 < 55
                buttons.left = after % 120 >= 60 and after % 120 < 115
                buttons.a = after % 45 < 30
            elseif after >= 4700 then
                buttons.start = after % 103 < 4
            end
        else
            buttons.right = elapsed % 180 < 20
            buttons.left = elapsed % 180 >= 90 and elapsed % 180 < 110
            buttons.y = elapsed % 24 < 5
            buttons.b = elapsed % 60 >= 10 and elapsed % 60 < 15
        end
    end
    if probe_ant_reaction and first_ant_emergence then
        local elapsed = frame - first_ant_emergence
        if elapsed == 4 then print('ANT_REACTION_PAD,' .. frame) end
        if elapsed >= 4 and elapsed < 46 then buttons = {right = true} end
    end
    emu.setInput(buttons, 0)
end, emu.eventType.inputPolled)

emu.addEventCallback(function()
    frame = frame + 1
    if probe_ant_reaction and first_ant_emergence then
        local elapsed = frame - first_ant_emergence
        if elapsed >= 1 and elapsed <= 56 then
            print(string.format('ANT_REACTION,%d,%d,%d,%d,%d,%d,%d', frame, elapsed,
                word(0x0EF8), word(0x0CC8), word(0x0CCA), word(0x0238), word(0x0EFA)))
        end
    end
    if probe_credits and staged_final_boss and not health_fixture_applied and frame >= submit + 450
        and word(0x0EFA) == 16 then
        emu.write(0x0EFA, 1, mem)
        if credit_player_fixture and word(0x0EF8) == 2 then
            emu.write(0x0EF8, 4, mem)
            print('CREDITS_PROBE_ASSISTED_PLAYER,' .. frame)
        end
        health_fixture_applied = true
        print('CREDITS_PROBE_ASSISTED_HP,' .. frame)
    end
    local credits_capture = probe_credits and frame > submit + 480 and (frame - submit) % 600 == 0
    local debug_capture = probe_debug and frame == submit + 800
    if heart_pickup_assist and pickup_actor_frame then
        local elapsed = frame - pickup_actor_frame
        if elapsed == 3 or elapsed == 44 then
            local slot = pickup_actor_slot
            local gap = elapsed == 3 and 28 or 0
            if heart_pickup_showcase and elapsed == 3 then
                local x = word(0x0CC8 + slot) - 32
                write_word(0x0CC8 + slot, x)
                print(string.format('HEALTH_PICKUP_SHOWCASE,%d,%d', frame, x))
            end
            write_word(0x0CC8, word(0x0CC8 + slot) - gap)
            write_word(0x0CF0, word(0x0CF0 + slot))
            print(string.format('HEALTH_PICKUP_POSITION_FIXTURE,%d,%d', frame, gap))
        end
    end
    if heart_pickup_trial and pickup_actor_frame and
        (not pickup_screenshot_frame or frame <= pickup_screenshot_frame + 16) then
        local oam = emu.memType.snesSpriteRam
        for index = 0, 127 do
            local address = index * 4
            local tile = emu.read(address + 2, oam)
            local attr = emu.read(address + 3, oam)
            local sprite_y = emu.read(address + 1, oam)
            local flags = emu.read(512 + index // 4, oam) >> (index % 4 * 2)
            if (tile == 0x4E or tile == 0xE4) and (attr & 1) == 1 and
                (flags & 1) == 0 and sprite_y > 33 and sprite_y < 196 then
                pickup_screenshot_frame = pickup_screenshot_frame or frame
                print(string.format('HEALTH_PICKUP_VISIBLE,%d,%d,%d,%02X,%02X,%d', frame,
                    emu.read(address, oam), sprite_y, tile, attr, flags & 3))
                break
            end
        end
    end
    local pickup_capture = heart_pickup_trial and pickup_actor_frame and
        ((frame >= pickup_actor_frame and (frame - pickup_actor_frame) % 90 == 0) or
         (pickup_screenshot_frame and frame >= pickup_screenshot_frame and frame <= pickup_screenshot_frame + 16))
    local emergence_elapsed = first_ant_emergence and frame - first_ant_emergence
    local emergence_capture = emergence_elapsed == 1 or emergence_elapsed == 9
        or emergence_elapsed == 25 or emergence_elapsed == 35
    if heart_pickup_trial and pickup_collected_frame and frame == pickup_collected_frame + 1 then
        print(string.format('HEALTH_PICKUP_RESULT,%d,%d', frame, word(0x0EF8)))
    end
    if frame == 1250 or frame == submit - 10 or frame == submit + 150 or frame == submit + 480
        or credits_capture or debug_capture or pickup_capture or emergence_capture or frame == pickup_screenshot_frame then
        local screen = emu.getScreenBuffer()
        local first = screen[0] and 0 or 1
        local f = assert(io.open('SCREEN_PREFIX' .. frame .. '.pixels', 'wb'))
        for position = first, first + 256 * 224 - 1 do
            f:write(string.pack('<I4', (screen[position] or 0) & 0xFFFFFFFF))
        end
        f:close()
    end
    if frame >= submit and frame % 30 == 0 then
        print(string.format('ENCOUNTER,%d,%04X,%04X,%04X,%04X,%04X,%04X', frame, word(0x0EF8),
            word(0x0EFA), word(0x0EFC), word(0x0238), word(0x0224), word(0x0226)))
    end
    if boss_win_frame then
        local mode = word(0x12FE)
        if mode ~= last_ending_mode or credits_capture then
            local score = word(0x021E) + emu.read(0x0220, mem) * 65536
            print(string.format('CREDITS_STATE,%d,%04X,%04X,%d,%04X,%04X,%04X,%04X,%04X',
                frame, mode, word(0x0EF8), score, word(0x021A), word(0x0224), word(0x0226),
                word(0x0228), word(0x022A)))
            last_ending_mode = mode
        end
        if credits_capture then
            local vram = emu.memType.snesVideoRam
            local base = word(0x1309)
            local cells = {}
            for index = 0, 5 do
                local at = (base + 0x2D + index) * 2
                cells[#cells + 1] = string.format('%04X', emu.read(at, vram) + 256 * emu.read(at + 1, vram))
            end
            local pattern = 2166136261
            for offset = 0, 79 do
                pattern = ((pattern ~ emu.read(0xC750 + offset, vram)) * 16777619) & 0xFFFFFFFF
            end
            print(string.format('CREDITS_HUD,%d,%04X,%04X,%08X,%s',
                frame, word(0x0230), base, pattern, table.concat(cells, ',')))
            print(string.format('CREDITS_SCORE_HUD,%d,%04X,%s', frame, word(0x0230), hud_cells(0x316)))
        end
    end
    if frame == submit + 480 then
        local vram = emu.memType.snesVideoRam
        print(string.format('TOP_HUD_CELLS,%d,%04X,%s', frame, word(0x0EF8), hud_cells(0x2D)))
        print(string.format('SCORE_HUD_CELLS,%d,%04X,%s', frame, word(0x0EF8), hud_cells(0x316)))
        local oam = emu.memType.snesSpriteRam
        local cape_count = 0
        for slot = 123, 127 do
            local at = slot * 4
            if emu.read(at + 1, oam) == 9 and emu.read(at + 2, oam) == 0x4C and
                emu.read(at + 3, oam) == 0x38 then cape_count = cape_count + 1 end
        end
        if cape_count > 0 then
            local digest = 2166136261
            for _, tile in ipairs({0x0980, 0x09A0, 0x0B80, 0x0BA0}) do
                for offset = 0, 31 do
                    digest = ((digest ~ emu.read(tile + offset, vram)) * 16777619) & 0xFFFFFFFF
                end
            end
            local cgram = emu.memType.snesCgRam
            local red = emu.read(0x198, cgram) + 256 * emu.read(0x199, cgram)
            print(string.format('TOP_HUD_NATIVE_CAPES,%d,%d,%08X,%04X', frame, cape_count, digest, red))
        end
    end
    if frame >= submit and (probe_ant or probe_ammo) then
        local current = string.format('%04X,%04X,%04X,%04X,%04X', word(0x0EF8),
            word(0x0EFA), word(0x0238), word(0x0224), word(0x0226))
        if current ~= last_encounter then
            print(string.format('ENCOUNTER_CHANGE,%d,%s', frame, current))
            last_encounter = current
        end
    end
    local limit = heart_pickup_trial and 2400 or probe_credits and (boss_win_frame and 15000 or 6000) or
        probe_debug and 850 or probe_ammo and 2950 or probe_ant and 1100 or 510
    if frame >= submit + limit then
        print('PASSWORD_CAPTURE_DONE')
        emu.stop(0)
    end
end, emu.eventType.endFrame)
