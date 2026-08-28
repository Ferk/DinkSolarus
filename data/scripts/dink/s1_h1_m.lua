local port_state = require("scripts/dink/port_state")
local depth = require("scripts/dink/depth")
local speech = require("scripts/dink/speech")

local s1_h1_m = {}

local function say_sequence(map, mother, lines, on_finished)
  local hero = map:get_hero()
  local entries = {}

  for _, line in ipairs(lines) do
    entries[#entries + 1] = {
      entity = line.speaker == "mother" and mother or hero,
      text = line.text,
    }
  end

  speech.sequence(entries, {
    hero = hero,
    blocking = true,
    on_finished = on_finished,
  })
end

local function run_opening(map, mother)
  sol.timer.start(map, 700, function()
    if port_state.globals.story ~= 0 then
      return
    end

    say_sequence(map, mother, {
      { speaker = "mother", text = "`#Dink, would you go feed the pigs?" },
      { speaker = "hero", text = "What, now?" },
      { speaker = "mother", text = "`#YES, NOW." },
    }, function()
      port_state.globals.story = 1
    end)
  end)
end

function s1_h1_m.bind(map)
  local mother = map:get_entity("mother")
  if mother == nil then
    return nil
  end

  local sprite = mother:get_sprite()
  if sprite ~= nil then
    sprite:set_animation("frame_1")
  end
  depth.register(mother)
  mother:set_traversable_by("hero", false)
  mother:set_traversable_by("custom_entity", false)

  function mother:on_interaction()
    if port_state.globals.story == 0 then
      return true
    end

    if port_state.globals.pig_story == 1 then
      say_sequence(map, mother, {
        { speaker = "hero", text = "I'm finished with my chores, mother." },
        { speaker = "mother", text = "`#Good boy.  Go visit our neighbors while I prepare dinner." },
      })
      return true
    end

    say_sequence(map, mother, {
      { speaker = "hero", text = "Mother, how do I feed the pigs?  I forgot!" },
      { speaker = "mother", text = "`#That's very amusing, Dink.  You get the sack of feed, and you" },
      { speaker = "mother", text = "`#sprinkle it in the pig pen.  And don't tease them!" },
    })
    return true
  end

  function mother:on_interaction_item()
    return mother:on_interaction()
  end

  run_opening(map, mother)

  return mother
end

return s1_h1_m
