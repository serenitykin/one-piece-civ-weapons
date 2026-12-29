--!strict
-- The flintlock in this player's hands: tap or hold, the closing ring, and what every shot looks like.
-- The ring is only a picture of the server's own timing; FlintlockServer decides what is hit.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local weapons = ReplicatedStorage:WaitForChild("Weapons")
local C = require(weapons:WaitForChild("Flintlock")) :: any
local request = weapons:WaitForChild("FlintlockRequest") :: RemoteEvent
local notify = weapons:WaitForChild("FlintlockNotify") :: RemoteEvent
local kit = ReplicatedStorage:WaitForChild("ElasticAbilities")
local AnimeVfx = require(kit:WaitForChild("AnimeVfx")) :: any
local Telegraph = require(kit:WaitForChild("Telegraph")) :: any
local UiStyle = require(ReplicatedStorage:WaitForChild("Civ"):WaitForChild("UiStyle")) :: any
local make, lettering = UiStyle.make, UiStyle.lettering
local player = Players.LocalPlayer
local FIRE, FOAM = Color3.fromRGB(255, 178, 60), Color3.fromRGB(250, 253, 252)
local ROUND = UDim.new(1, 0)
local vfx = AnimeVfx.new("FlintlockVfx")

-- Everything alive, players or not ----------------------------------------------------------------
local living: { [Humanoid]: boolean } = {}
workspace.DescendantAdded:Connect(function(thing)
	if thing:IsA("Humanoid") then
		living[thing] = true
	end
end)
workspace.DescendantRemoving:Connect(function(thing)
	if thing:IsA("Humanoid") then
		living[thing] = nil
	end
end)
for _, thing in workspace:GetDescendants() do
	if thing:IsA("Humanoid") then
		living[thing] = true
	end
end

-- The ring --------------------------------------------------------------------------------------------
local gui = make("ScreenGui", player:WaitForChild("PlayerGui"), { Name = "FlintlockGui", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = 4, ZIndexBehavior = Enum.ZIndexBehavior.Sibling })
local function circle(name: string, thickness: number, color: Color3, order: number): (Frame, UIStroke, UIStroke)
	local frame = make("Frame", gui, { Name = name, AnchorPoint = Vector2.new(0.5, 0.5), BackgroundTransparency = 1, BackgroundColor3 = color, Visible = false, ZIndex = order })
	make("UICorner", frame, { CornerRadius = ROUND })
	local ink = make("UIStroke", frame, { Name = "Ink", Thickness = thickness + 3, Color = UiStyle.ink })
	local over = make("Frame", frame, { Name = "Line", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, 3, 1, 3), BackgroundTransparency = 1, ZIndex = order + 1 })
	make("UICorner", over, { CornerRadius = ROUND })
	return frame, make("UIStroke", over, { Thickness = thickness, Color = color }), ink
end
local spot, spotLine = circle("Spot", 4, UiStyle.white, 2) -- sits on the target
local closing, closingLine = circle("Closing", 5, UiStyle.gold, 4) -- shrinks onto it
local reach = circle("Reach", 3, UiStyle.white, 1) -- at the mouse while nobody is in range
local ticks = {}
for i = 0, 3 do
	local tick = make("Frame", gui, { Name = "Tick", AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(20, 7), Rotation = i * 90, BackgroundColor3 = UiStyle.gold, BorderSizePixel = 0, Visible = false, ZIndex = 6 })
	make("UIStroke", tick, { Thickness = 2.5, Color = UiStyle.ink })
	ticks[i + 1] = tick
end

-- Aiming ----------------------------------------------------------------------------------------------
local held: { since: number, sights: boolean, center: boolean, target: Model?, targetSince: number, seenAt: number, otherAt: number?, mouse: Vector2, look: Vector3, movedAt: number, from: Vector2?, health: number, lockedAt: number? }? = nil
local readyAt = 0
local early: { center: boolean }? = nil -- pressed while still loading, and not let go yet

local function body(): (Model?, Humanoid?, BasePart?)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not character or not humanoid or not root or humanoid.Health <= 0 then
		return nil, nil, nil
	end
	return character, humanoid, root
end

local function gun(): Tool?
	local character = player.Character
	local tool = character and character:FindFirstChildOfClass("Tool")
	return if tool and tool:GetAttribute("Weapon") == C.name then tool else nil
end

local function pointer(center: boolean): Vector2
	local locked = UserInputService.MouseBehavior == Enum.MouseBehavior.LockCenter -- shift lock, first person
	if not center and not locked and UserInputService.PreferredInput ~= Enum.PreferredInput.Gamepad then
		return UserInputService:GetMouseLocation()
	end
	return workspace.CurrentCamera.ViewportSize / 2
end

local function aimPoint(at: Vector2): Vector3
	local ray = workspace.CurrentCamera:ViewportPointToRay(at.X, at.Y)
	local params = RaycastParams.new()
	params.FilterDescendantsInstances = { player.Character :: any }
	local hit = workspace:Raycast(ray.Origin, ray.Direction * 400, params)
	return if hit then hit.Position else ray.Origin + ray.Direction * 400
end

-- The body turns smoothly towards the aim, and keeps facing it for a moment after the shot.
local turning: { humanoid: Humanoid, align: AlignOrientation, till: number }? = nil
local function stopTurning()
	if turning then
		turning.humanoid.AutoRotate = true
		local at = turning.align.Attachment0
		turning.align:Destroy()
		if at then
			at:Destroy()
		end
		turning = nil
	end
end
local function face(humanoid: Humanoid, root: BasePart, point: Vector3, seconds: number)
	local flat = (point - root.Position) * Vector3.new(1, 0, 1)
	if humanoid.Sit then
		stopTurning()
		return
	elseif flat.Magnitude < 0.5 then
		return
	end
	if not turning or turning.humanoid ~= humanoid then
		stopTurning()
		local at = make("Attachment", root, { Name = "FlintFacing" })
		local align = make("AlignOrientation", root, { Name = "FlintFacing", Mode = Enum.OrientationAlignmentMode.OneAttachment, Attachment0 = at, MaxTorque = 1e7, Responsiveness = 45 })
		humanoid.AutoRotate = false
		turning = { humanoid = humanoid, align = align, till = 0 }
	end
	local now = turning :: any
	now.align.CFrame = CFrame.lookAlong(Vector3.zero, flat)
	now.till = os.clock() + seconds
end

-- The gun arm follows the aim up and down, on every shooter in view.
local arms: { [Model]: { point: Vector3, till: number, pitch: number } } = {}
local function pointArm(character: Model, point: Vector3, seconds: number)
	local arm = arms[character]
	if arm then
		arm.point, arm.till = point, os.clock() + seconds
	else
		arms[character] = { point = point, till = os.clock() + seconds, pitch = 0 }
	end
end
RunService.PreSimulation:Connect(function(dt: number)
	for character, arm in arms do
		local torso = character:FindFirstChild("Torso") :: BasePart?
		local shoulder = torso and torso:FindFirstChild("Right Shoulder")
		local on = os.clock() < arm.till and character:FindFirstChildOfClass("Tool") ~= nil
		if not torso or not shoulder or not shoulder:IsA("Motor6D") or not character.Parent or (not on and math.abs(arm.pitch) < 0.01) then
			arms[character] = nil
			continue
		end
		local to = arm.point - (torso.Position + Vector3.new(0, 0.5, 0))
		local want = if on then math.clamp(math.atan2(to.Y, (to * Vector3.new(1, 0, 1)).Magnitude), -1.2, 1.2) else 0
		arm.pitch += (want - arm.pitch) * (1 - math.exp(-22 * dt))
		shoulder.Transform = CFrame.Angles(0, 0, arm.pitch) * shoulder.Transform
	end
end)

-- The living body nearest to the pointer on screen.
local function nearest(character: Model, at: Vector2, within: number): Model?
	local camera, best, bestFar = workspace.CurrentCamera, nil :: Model?, within
	for humanoid in living do
		local model = humanoid.Parent
		local to = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
		if not model or not model:IsA("Model") or model == character or not to or humanoid.Health <= 0 then
			continue
		end
		local seen, onScreen = camera:WorldToViewportPoint(to.Position)
		local far = (Vector2.new(seen.X, seen.Y) - at).Magnitude
		if onScreen and far < bestFar and C.canSee(character, model, C.lockRange) then
			best, bestFar = model, far
		end
	end
	return best
end

local function hideRing()
	spot.Visible, closing.Visible, reach.Visible = false, false, false
	for _, tick in ticks do
		tick.Visible = false
	end
end

local shots: { [Tool]: number } = {} -- when each gun in view last went off
local function letGo()
	held = nil
	hideRing()
end

local function lower()
	early = nil
	if held then
		letGo()
		request:FireServer("Lower")
	end
end

local function press(center: boolean)
	local _, humanoid = body()
	early = nil
	if held or not humanoid or not gun() or player:GetAttribute("Steering") then
		return
	elseif os.clock() < readyAt then
		early = { center = center }
		return
	end
	held = { since = os.clock(), sights = false, center = center, target = nil, targetSince = 0, seenAt = 0, mouse = pointer(center), look = workspace.CurrentCamera.CFrame.LookVector, movedAt = 0, health = humanoid.Health, lockedAt = nil }
	request:FireServer("Raise")
end

local function release()
	early = nil
	local now = held
	local _, humanoid, root = body()
	if not now then
		return
	elseif not humanoid or not root then
		lower()
		return
	end
	local point = aimPoint(pointer(now.center))
	local to = now.lockedAt and now.target and now.target:FindFirstChild("HumanoidRootPart") :: BasePart?
	face(humanoid, root, if to then to.Position else point, 0.4)
	pointArm(humanoid.Parent :: Model, if to then to.Position else point, 0.4)
	readyAt = os.clock() + C.reload
	request:FireServer("Fire", point)
	letGo()
end

local function drawRing(now: any, at: Vector2, unit: number)
	local target = now.target
	local to = target and target:FindFirstChild("HumanoidRootPart") :: BasePart?
	reach.Visible = to == nil
	reach.Position, reach.Size = UDim2.fromOffset(at.X, at.Y), UDim2.fromOffset(54 * unit, 54 * unit)
	spot.Visible, closing.Visible = to ~= nil, to ~= nil and now.lockedAt == nil
	if not to then
		for _, tick in ticks do
			tick.Visible = false
		end
		return
	end
	local camera = workspace.CurrentCamera
	local seen = camera:WorldToViewportPoint(to.Position)
	local tall = camera.ViewportSize.Y * 5 / (2 * math.max(seen.Z, 1) * math.tan(math.rad(camera.FieldOfView / 2))) -- a fighter is 5 studs tall
	local size = math.clamp(tall * 0.7, 46 * unit, 170 * unit)
	local spotAt = Vector2.new(seen.X, seen.Y)
	if now.from then -- glide over from the mouse, or from the last target
		spotAt = spotAt:Lerp(now.from, math.exp(-16 * (os.clock() - now.targetSince)))
	end
	now.drawn = spotAt
	spot.Visible, closing.Visible = seen.Z > 0, seen.Z > 0 and now.lockedAt == nil
	local place = UDim2.fromOffset(spotAt.X, spotAt.Y)
	local share = C.share(now.targetSince, os.clock())
	local pop = if now.lockedAt then math.clamp((os.clock() - now.lockedAt) / 0.16, 0, 1) else 0
	spot.Position, closing.Position = place, place
	spot.Size = UDim2.fromOffset(size, size) + (if now.lockedAt then UDim2.fromOffset(size * 0.3 * (1 - pop), size * 0.3 * (1 - pop)) else UDim2.new())
	spot.BackgroundTransparency = if now.lockedAt then 0.45 + 0.4 * pop else 0.88
	spotLine.Color = if now.lockedAt then UiStyle.gold else UiStyle.white
	local wide = size * C.ringScale(share)
	closing.Size = UDim2.fromOffset(wide, wide)
	closingLine.Thickness = 3 + 3 * share
	for i, tick in ticks do -- four marks snap in once the ring has closed
		local a = (i - 1) * math.pi / 2
		local out = size / 2 + 16 + 30 * (1 - pop)
		tick.Visible = now.lockedAt ~= nil and seen.Z > 0
		tick.Position = place + UDim2.fromOffset(math.cos(a) * out, math.sin(a) * out)
	end
end

-- Turns the camera just enough to keep the target well inside the screen. Turning it by hand wins.
local function follow(point: Vector3, dt: number)
	local camera = workspace.CurrentCamera
	if camera.CameraType ~= Enum.CameraType.Custom or UserInputService:IsMouseButtonPressed(Enum.UserInputType.MouseButton2) then
		return
	end
	local at = camera.CFrame:PointToObjectSpace(point)
	local tall = math.rad(camera.FieldOfView / 2)
	local wide = math.atan(math.tan(tall) * camera.ViewportSize.X / camera.ViewportSize.Y)
	local yaw, pitch = math.atan2(at.X, -at.Z), math.atan2(at.Y, math.sqrt(at.X ^ 2 + at.Z ^ 2))
	local function past(angle: number, limit: number): number
		return math.sign(angle) * math.max(math.abs(angle) - limit, 0)
	end
	local share = 1 - math.exp(-7 * dt)
	local right, up = past(yaw, wide * 0.5) * share, past(pitch, tall * 0.6) * share
	local climb = math.asin(math.clamp(camera.CFrame.LookVector.Y, -1, 1))
	up = math.clamp(climb + up, math.min(climb, -1), math.max(climb, 0.9)) - climb
	if math.abs(right) + math.abs(up) > 1e-5 then
		local middle = camera.Focus.Position
		camera.CFrame = CFrame.new(middle) * CFrame.Angles(0, -right, 0) * CFrame.fromAxisAngle(camera.CFrame.RightVector, up) * CFrame.new(-middle) * camera.CFrame
	end
end

local function aim(now: any, found: Model?, clock: number, at: Vector2)
	if found ~= now.target then
		now.from = if now.target and now.drawn then now.drawn else at
		now.target, now.targetSince, now.seenAt, now.lockedAt, now.otherAt = found, clock, clock, nil, nil
		request:FireServer("Target", found)
	end
end

local function aimStep(dt: number)
	if early and os.clock() >= readyAt then
		press(early.center)
	end
	local now = held
	if not now then
		return
	end
	local character, humanoid, root = body()
	if not character or not humanoid or not root or not gun() then
		lower()
		return
	elseif os.clock() - now.since < C.sightsAfter then
		return
	end
	now.sights = true
	local at, unit = pointer(now.center), workspace.CurrentCamera.ViewportSize.Y / 1080
	local clock = os.clock()
	-- Once caught, a target is held wherever the mouse is. Only a mouse moved onto somebody else changes it.
	local look = workspace.CurrentCamera.CFrame.LookVector
	local centred = at == workspace.CurrentCamera.ViewportSize / 2 -- aiming by turning the camera
	if (at - now.mouse).Magnitude > 2 or (centred and (look - now.look).Magnitude > 0.002) then
		now.movedAt = clock
	end
	now.mouse, now.look = at, look
	if now.target and C.canSee(character, now.target, C.keepRange) then
		now.seenAt = clock
	end
	local alive = now.target and now.target:FindFirstChildOfClass("Humanoid")
	if not now.target or not alive or alive.Health <= 0 or clock - now.seenAt > C.grace then
		aim(now, nearest(character, at, math.huge), clock, at)
	elseif clock - now.movedAt < 0.25 then
		local other = nearest(character, at, C.pick * unit)
		now.otherAt = if other and other ~= now.target then now.otherAt or clock else nil
		if now.otherAt and clock - now.otherAt > C.switch then
			aim(now, other, clock, at)
		end
	else
		now.otherAt = nil
	end
	if humanoid.Health < now.health then -- hit while aiming: start again, as on the server
		now.targetSince, now.lockedAt = clock, nil
	end
	now.health = humanoid.Health
	if now.target and not now.lockedAt and C.isLocked(now.targetSince, clock, 0) then
		now.lockedAt = clock
	end
	local to = now.target and now.target:FindFirstChild("HumanoidRootPart") :: BasePart?
	local point = if to then to.Position else aimPoint(at)
	face(humanoid, root, point, 0.1)
	pointArm(character, point, 0.1)
	if to and not (centred and clock - now.movedAt < 0.25) then
		follow(point, dt)
		now.look = workspace.CurrentCamera.CFrame.LookVector -- this turn was not the player's
	end
	drawRing(now, at, unit)
end

-- Buttons -----------------------------------------------------------------------------------------------
-- Mouse and controller: press and let go. Touch: tap where to shoot, or hold the button to take aim.
local function hook(tool: Instance)
	if not tool:IsA("Tool") then
		return
	end
	tool.Activated:Connect(function()
		if tool.Parent == player.Character then
			press(false)
			if UserInputService.PreferredInput == Enum.PreferredInput.Touch then
				release()
			end
		end
	end)
	tool.Deactivated:Connect(function()
		if UserInputService.PreferredInput ~= Enum.PreferredInput.Touch then
			release()
		end
	end)
	tool.Unequipped:Connect(lower)
end
CollectionService:GetInstanceAddedSignal("Flintlock"):Connect(hook)
for _, tool in CollectionService:GetTagged("Flintlock") do
	hook(tool)
end
local aimButton = make("TextButton", gui, { Name = "Aim", Text = "", BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(1, -150, 1, -170), Size = UDim2.fromOffset(74, 74), Visible = false })
lettering(UiStyle.disc(aimButton, 74, {}), { Size = UDim2.fromScale(1, 1), Text = "AIM", TextSize = 20, ZIndex = 4 })
aimButton.InputBegan:Connect(function(input)
	if input.UserInputType == Enum.UserInputType.Touch then
		press(true)
	end
end)
aimButton.InputEnded:Connect(function(input)
	if input.UserInputType == Enum.UserInputType.Touch then
		release()
	end
end)
UserInputService.WindowFocusReleased:Connect(lower)

-- What everyone sees --------------------------------------------------------------------------------------
type Flash = { from: Vector3, to: Vector3, hit: boolean, locked: boolean, at: number, seed: number }
local flashes: { Flash } = {}
local puffs: { { part: Part, at: Vector3, speed: Vector3, size: number, began: number } } = {}
local watchers: { [Model]: BillboardGui } = {}

local function muzzleOf(character: Model): Vector3?
	local tool = character:FindFirstChildOfClass("Tool")
	local muzzle = tool and tool:FindFirstChild("Muzzle", true)
	if muzzle and muzzle:IsA("Attachment") then
		return muzzle.WorldPosition
	end
	local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
	return root and (root.CFrame * CFrame.new(1.5, 0.6, -3.2)).Position
end

local function smoke(at: Vector3, along: Vector3)
	for i = 1, 5 do
		local part = Instance.new("Part")
		part.Name, part.Shape, part.Material, part.Color = "FlintSmoke", Enum.PartType.Ball, Enum.Material.SmoothPlastic, FOAM
		part.Anchored, part.CanCollide, part.CanQuery, part.CanTouch, part.CastShadow = true, false, false, false, false
		part.Size = Vector3.one * 0.1
		part.Position = at
		part.Parent = workspace.CurrentCamera
		local side = Vector3.new(math.random() - 0.5, math.random() - 0.2, math.random() - 0.5)
		table.insert(puffs, { part = part, at = at + along * i * 0.35, speed = along * (7 - i) + side * 4, size = 0.6 + math.random() * 0.7, began = os.clock() })
	end
end

notify.OnClientEvent:Connect(function(what: string, character: Model?, a: any, b: any, c: any)
	if not character or not character.Parent then
		return
	elseif what == "shot" then
		local from = muzzleOf(character)
		if from and typeof(a) == "Vector3" then
			local tool = character:FindFirstChildOfClass("Tool")
			if tool then
				shots[tool] = os.clock()
				pointArm(character, a, 0.4)
			end
			table.insert(flashes, { from = from, to = a, hit = b == true, locked = c == true, at = os.clock(), seed = math.random(1, 1e6) })
			if (a - from).Magnitude > 0.1 then
				smoke(from, (a - from).Unit)
			end
		end
	elseif what == "watched" then -- someone is taking aim at this player: show who
		local mark = watchers[character]
		if mark then
			mark:Destroy()
			watchers[character] = nil
		end
		local head = character:FindFirstChild("Head")
		if a == true and head then
			local sign = make("BillboardGui", player:WaitForChild("PlayerGui"), { Name = "Watched", Adornee = head, Size = UDim2.fromOffset(60, 70), StudsOffsetWorldSpace = Vector3.new(0, 2.6, 0), AlwaysOnTop = true })
			lettering(sign, { Size = UDim2.fromScale(1, 1), Text = "!", TextSize = 60, TextColor3 = UiStyle.gold })
			watchers[character] = sign
		end
	end
end)

local blinks: { [Model]: { lit: any, from: number, at: number } } = {}
local function lookAtOthers()
	local now = workspace:GetServerTimeNow()
	for _, other in Players:GetPlayers() do
		local character = other.Character
		if not character then
			continue
		end
		local mark = character:FindFirstChild("FlintTarget") :: ObjectValue?
		local to = other ~= player and mark and mark.Value and mark.Value:FindFirstChild("HumanoidRootPart") :: BasePart?
		if to then
			pointArm(character, to.Position, 0.1)
		end
		-- Project rule: an attack warns with a red blink. Here it comes just before the ring closes.
		local at = character:GetAttribute("FlintLockAt")
		local blink = blinks[character]
		if blink and blink.at ~= at then
			blink.lit:destroy()
			blinks[character] = nil
			blink = nil
		end
		if at and not blink and now >= at - C.warning and now < at then
			blink = { lit = Telegraph.new(character, C.warning), from = at - C.warning, at = at }
			blinks[character] = blink
		end
		if blink then
			blink.lit:update(now - blink.from)
		end
	end
	for humanoid in living do -- a slowed runner drags a ring round the ankles
		local model = humanoid.Parent
		local till = model and model:GetAttribute("SlowedUntil")
		local root = till and model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
		if root and till > now and (root.Position - workspace.CurrentCamera.CFrame.Position).Magnitude < 200 then
			local turn = CFrame.Angles(math.pi / 2, 0, 0)
			local beat = 0.12 * math.sin(now * 9)
			vfx:ring(CFrame.new(root.Position - Vector3.new(0, 2.3, 0)) * turn, 1.75 + beat, 0.28, UiStyle.sea, 0, false)
			vfx:ring(CFrame.new(root.Position - Vector3.new(0, 1.7, 0)) * turn, 1.6 - beat, 0.18, FOAM, 0, false)
		end
	end
end

-- Hammer falls, steel flips open, hand kicks up; near the end of the reload everything is set again.
local function moveGuns()
	for tool, at in shots do
		local age = os.clock() - at
		local over = age > C.reload or not tool:IsDescendantOf(workspace)
		local set = math.clamp((age - C.reload + 0.6) / 0.4, 0, 1)
		local share: any = {
			Hammer = math.min(age / 0.05, 1 - set),
			Frizzen = math.min(math.clamp((age - 0.03) / 0.06, 0, 1), 1 - set),
			Trigger = 1 - math.clamp((age - 0.08) / 0.15, 0, 1),
		}
		for name, angles in C.turns do
			local joint = tool:FindFirstChild(name .. "Turn", true)
			if joint and joint:IsA("Weld") then
				local angle = angles[1] + (angles[2] - angles[1]) * (if over then 0 else share[name])
				joint.C0 = (joint:GetAttribute("Pin") :: CFrame) * CFrame.Angles(0, 0, -math.rad(angle))
			end
		end
		local arm = tool.Parent and tool.Parent:FindFirstChild("Right Arm")
		local grip = arm and arm:FindFirstChild("RightGrip")
		if grip and grip:IsA("Weld") then
			local kick = if over then 0 else math.min(age / 0.04, 1) * math.exp(-math.max(age - 0.04, 0) * 9)
			grip.C0 = CFrame.new(0, -1, 0) * CFrame.Angles(-math.pi / 2, 0, 0) * CFrame.Angles(math.rad(32) * kick, 0, 0)
		end
		if over then
			shots[tool] = nil
		end
	end
end

local shift = 0 -- 0 = normal camera, 1 = over the shoulder
RunService:BindToRenderStep("Flintlock", Enum.RenderPriority.Camera.Value + 1, function(dt: number)
	local _, humanoid = body()
	local want = if held and held.sights then 1 else 0
	if humanoid and (shift > 0 or want > 0) then
		shift = if math.abs(want - shift) < 0.004 then want else shift + (want - shift) * (1 - math.exp(-12 * dt))
		humanoid.CameraOffset = C.shoulder * shift
	end
	moveGuns()
	aimButton.Visible = UserInputService.PreferredInput == Enum.PreferredInput.Touch and gun() ~= nil and not player:GetAttribute("Steering")
	aimStep(dt)
	if turning and os.clock() > turning.till then
		stopTurning()
	end
	vfx:begin()
	lookAtOthers()
	for i = #flashes, 1, -1 do
		local f = flashes[i]
		local age = os.clock() - f.at
		if age > 0.34 then
			table.remove(flashes, i)
			continue
		end
		vfx:star(f.from, 2.1, age / 0.16, 9, FIRE, f.seed)
		local fly = math.clamp(age / 0.07, 0, 1) -- the streak catches up with itself
		local tail = math.clamp((age - 0.04) / 0.12, 0, 1)
		if tail < 1 then
			local a, b = f.from:Lerp(f.to, tail), f.from:Lerp(f.to, fly)
			vfx:line(a, b, 0.12, 0.42, UiStyle.ink, 0, 0, 0)
			vfx:line(a, b, 0.02, 0.26, if f.locked then UiStyle.gold else FOAM, 0, 0, 0.2)
		end
		if f.hit then
			vfx:star(f.to, 2.6, (age - 0.06) / 0.26, 10, FIRE, f.seed + 1)
		end
	end
	vfx:finish()
	for i = #puffs, 1, -1 do -- smoke swells, then shrinks away
		local p = puffs[i]
		local t = (os.clock() - p.began) / 0.7
		if t >= 1 then
			p.part:Destroy()
			table.remove(puffs, i)
		else
			p.part.Size = Vector3.one * math.max(0.06, p.size * math.min(1, 0.4 + t * 3) * (1 - math.clamp((t - 0.45) / 0.55, 0, 1) ^ 2))
			p.part.Position = p.at + p.speed * (1 - math.exp(-3 * t)) / 3
		end
	end
end)
