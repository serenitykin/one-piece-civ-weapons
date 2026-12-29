-- Command Bar, Edit mode: turns the uploaded model into ReplicatedStorage.Weapons.CutlassTool.
-- First insert the asset as ServerStorage.CutlassImport. Replaces the plain stand-in sword.
-- Sword space (src/Weapons/Cutlass.luau): +X tip, -Y cutting edge, origin in the middle of the grip.
-- Run 2026-12-28; the edge leads in all three swings. After changing `offset` in Weapons.Cutlass, set Grip again (last lines).
local source = game.ServerStorage.CutlassImport:Clone()
local weapons = game.ReplicatedStorage.Weapons
local C = require(weapons.Cutlass:Clone())
local sword = source:GetPivot() * CFrame.Angles(0, math.pi, 0) -- Studio's import turns models half round

local tool = Instance.new("Tool")
tool.Name = "CutlassTool"
local handle: MeshPart
for _, name in { "Hilt", "Hilt_Ink", "Blade", "Blade_Ink" } do
	local part = source:FindFirstChild("Cutlass_" .. name .. ".001", true) or source:FindFirstChild("Cutlass_" .. name, true)
	part = part:Clone()
	part.Name = if name == "Hilt" then "Handle" else name
	part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery, part.Massless = false, false, false, false, true
	part.Material = Enum.Material.SmoothPlastic
	part.CastShadow = part.TextureID ~= ""
	part.Color = if part.TextureID ~= "" then Color3.new(1, 1, 1) else Color3.fromRGB(28, 24, 38)
	part.Parent = tool
	if name == "Hilt" then
		handle = part
	else
		local joint = Instance.new("Weld")
		joint.Name, joint.Part0, joint.Part1 = name, handle, part
		joint.C0 = handle.CFrame:ToObjectSpace(part.CFrame)
		joint.Parent = handle
	end
end
tool.Grip = handle.CFrame:ToObjectSpace(sword * C.hand)

local old = weapons:FindFirstChild("CutlassTool")
if old then
	old:Destroy()
end
tool.Parent = weapons
source:Destroy()
game:GetService("ChangeHistoryService"):SetWaypoint("Build CutlassTool")
return #tool:GetChildren()
