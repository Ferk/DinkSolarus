local port_state = require("scripts/dink/port_state")

local bootstrap = {}

local function show_port_screen()
  local menu = {}
  local surface = sol.surface.create(640, 480)

  function menu:on_draw(dst_surface)
    surface:fill_color({ 24, 28, 32 })
    surface:fill_color({ 58, 132, 62 }, 96, 96, 448, 288)
    surface:fill_color({ 222, 198, 116 }, 112, 112, 416, 256)
    surface:fill_color({ 36, 44, 40 }, 128, 128, 384, 224)
    surface:draw(dst_surface)
  end

  function menu:on_key_pressed(key)
    if key == "escape" or key == "space" or key == "return" then
      sol.main.exit()
      return true
    end
  end

  sol.menu.start(sol.main, menu)
end

function bootstrap.start()
  port_state.initialize()
  show_port_screen()
end

return bootstrap
