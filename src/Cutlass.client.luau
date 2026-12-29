--!strict
-- The cutlass in everybody's hands: carrying it, the three swings, the slash marks and the sparks.
-- This player's own swings start at once; CutlassServer decides what is hit.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local weapons = ReplicatedStorage:WaitForChild("Weapons")
local C = require(weapons:WaitForChild("Cutlass")) :: any
local canSee = (require(weapons:WaitForChild("Flintlock")) :: any).canSee
local request = weapons:WaitForChild("CutlassRequest") :: RemoteEvent
local notify = weapons:WaitForChild("CutlassNotify") :: RemoteEvent
local kit = ReplicatedStorage:WaitForChild("ElasticAbilities")
local AnimeVfx = require(kit:WaitForChild("AnimeVfx")) :: any
local CameraShake = require(kit:WaitForChild("CameraShake")) :: any
local RigPose = require(kit:WaitForChild("RigPose")) :: any
local Telegraph = require(kit:WaitForChild("Telegraph")) :: any
local player = Players.LocalPlayer
local INK, FOAM, GOLD = Color3.fromRGB(28, 24, 38), Color3.fromRGB(250, 253, 252), Color3.fromRGB(255, 206, 60)
local FLAT = Vector3.new(1, 0, 1)
local vfx = AnimeVfx.new("CutlassVfx")

-- Poses ----------------------------------------------------------------------------------------------
type Swing = { index: number, at: number, from: any, lit: any }
type Fighter = { rig: any, pose: any, swing: Swing?, root: BasePart, body: number, sway: number, step: number }
local fighters: { [Model]: Fighter } = {}

local function outCubic(x: number): number
	return 1 - (1 - x) ^ 3
end
local function inOut(x: number): number
	return x * x * (3 - 2 * x)
end

local SETTLE = 0.26 -- back to the carrying pose; the next slash may cut this short
-- The pose at a moment of a swing, and how much of the whole body takes part.
local function poseAt(swing: Swing, t: number): (any, number)
	local s = C.swings[swing.index]
	if t < s.windup then
		local share = outCubic(math.clamp(t / (s.windup * 0.85), 0, 1))
		return C.blend(swing.from, s.wind, share, true), math.min(t / 0.08, 1)
	end
	local u = (t - s.windup) / s.cut
	if u < 0.5 then
		return C.blend(s.wind, s.mid, u * 2), 1
	elseif u < 1 then
		return C.blend(s.mid, s.after, u * 2 - 1), 1
	end
	local hold = s.recover * 0.55
	local back = inOut(math.clamp((t - s.windup - s.cut - hold) / SETTLE, 0, 1))
	return C.blend(s.after, C.carry, back, true), 1 - back
end

local function swordOf(character: Model): Tool?
	local tool = character:FindFirstChildOfClass("Tool")
	return if tool and tool:GetAttribute("Weapon") == C.name then tool else nil
end

local function fighterOf(character: Model): Fighter?
	local fighter = fighters[character]
	local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not fighter and root and RigPose.isR6(character) then
		fighter = { rig = RigPose.new(character), pose = C.carry, swing = nil, root = root, body = 0, sway = 0, step = 0 }
		fighters[character] = fighter
	end
	return fighter
end

local function endSwing(fighter: Fighter)
	if fighter.swing and fighter.swing.lit then
		fighter.swing.lit:destroy()
	end
	fighter.swing = nil
end

local function play(character: Model, index: number, late: number)
	local fighter = fighterOf(character)
	if not fighter then
		return
	end
	local s = C.swings[index]
	local before = fighter.body
	endSwing(fighter)
	-- Project rule: an attack warns with a red blink. The second slash follows the first too closely for its own.
	fighter.swing = { index = index, at = os.clock() - late, from = fighter.pose, body = before, lit = if s.warn then Telegraph.new(character, s.windup) else nil } :: any
end

RunService.PreSimulation:Connect(function(dt: number)
	for _, other in Players:GetPlayers() do
		if other.Character and swordOf(other.Character) then
			fighterOf(other.Character)
		end
	end
	for character, fighter in fighters do
		local humanoid = character:FindFirstChildOfClass("Humanoid")
		if not character.Parent or not swordOf(character) or not humanoid or humanoid.Health <= 0 then
			endSwing(fighter)
			fighter.rig:release()
			fighters[character] = nil
			continue
		end
		local swing = fighter.swing
		local whole = 0
		local velocity = fighter.root.AssemblyLinearVelocity * FLAT
		local walking = if swing or humanoid.FloorMaterial == Enum.Material.Air then 0 else math.clamp(velocity.Magnitude / 16, 0, 1.4)
		fighter.sway += (walking - fighter.sway) * (1 - math.exp(-10 * dt))
		fighter.step += velocity.Magnitude * dt * 0.55
		if swing then
			local t = os.clock() - swing.at
			fighter.pose, whole = poseAt(swing, t)
			local s = C.swings[swing.index]
			if t < s.windup then -- a chained slash starts with the body already in it
				whole = math.max(whole, (swing :: any).body)
			elseif t > s.windup + s.cut + s.recover * 0.55 + SETTLE then
				endSwing(fighter)
			end
		else
			fighter.pose = C.sway(0.34 * fighter.sway * math.sin(fighter.step))
		end
		fighter.body = whole
		local legs = if humanoid.Sit then 0 else whole * (1 - math.clamp((velocity.Magnitude - 2) / 8, 0, 1))
		fighter.rig:apply(fighter.pose, { rightArm = 1, torso = whole, head = whole, leftArm = whole, leftLeg = legs, rightLeg = legs })
		local arm = character:FindFirstChild("Right Arm")
		local grip = arm and arm:FindFirstChild("RightGrip")
		if grip and grip:IsA("Weld") then
			grip.C0 = C.inArm(fighter.pose) * C.hand
		end
	end
end)

-- Swinging --------------------------------------------------------------------------------------------
local readyAt, last, waiting = 0, 0, 0 -- waiting = a click during a slash counts for the next one
local turning: { humanoid: Humanoid, align: AlignOrientation, till: number, root: BasePart, dir: Vector3, target: BasePart? }? = nil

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

local function face(humanoid: Humanoid, root: BasePart, dir: Vector3, target: BasePart?, seconds: number)
	stopTurning()
	local at = Instance.new("Attachment")
	at.Name, at.Parent = "CutlassFacing", root
	local align = Instance.new("AlignOrientation")
	align.Name, align.Mode, align.Attachment0 = "CutlassFacing", Enum.OrientationAlignmentMode.OneAttachment, at
	align.MaxTorque, align.Responsiveness, align.CFrame = 1e7, 60, CFrame.lookAlong(Vector3.zero, dir)
	align.Parent = root
	humanoid.AutoRotate = false
	turning = { humanoid = humanoid, align = align, till = os.clock() + seconds, root = root, dir = dir, target = target }
end

local function mouseDirection(root: BasePart): Vector3
	local camera = workspace.CurrentCamera
	local look = camera.CFrame.LookVector * FLAT
	if UserInputService.PreferredInput ~= Enum.PreferredInput.KeyboardAndMouse then
		look = root.CFrame.LookVector * FLAT -- touch and controller: where the fighter faces
	elseif UserInputService.MouseBehavior ~= Enum.MouseBehavior.LockCenter then
		local at = UserInputService:GetMouseLocation()
		local ray = camera:ViewportPointToRay(at.X, at.Y)
		-- Where the pointer meets the level the fighter stands on; above the horizon, simply that way.
		local down = (root.Position.Y - ray.Origin.Y) / ray.Direction.Y
		local far = ray.Origin + ray.Direction * (if down > 0 and down < 200 then down else 200)
		look = (far - root.Position) * FLAT
	end
	return if look.Magnitude > 0.1 then look.Unit else (root.CFrame.LookVector * FLAT).Unit
end

-- Somebody near and roughly that way: turn to them, so a jumping runner need not be under the pointer.
local function assisted(character: Model, root: BasePart, dir: Vector3): (Vector3, BasePart?)
	local best, found: BasePart?, bestScore = dir, nil, math.cos(math.rad(C.assistAngle))
	local params = OverlapParams.new()
	params.FilterDescendantsInstances = { character }
	for _, part in workspace:GetPartBoundsInRadius(root.Position, C.assist, params) do
		local model = part.Parent
		local alive = part.Name == "HumanoidRootPart" and model and model:FindFirstChildOfClass("Humanoid")
		if alive and alive.Health > 0 and canSee(character, model :: Model, C.assist * 1.5) then
			local to = (part.Position - root.Position) * FLAT
			local score = if to.Magnitude > 0.1 then to.Unit:Dot(dir) else 0
			if score > bestScore then
				best, found, bestScore = to.Unit, part, score
			end
		end
	end
	return best, found
end

local function slash()
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not character or not humanoid or not root or humanoid.Health <= 0 or humanoid.Sit or not swordOf(character) then
		waiting = 0
		return
	end
	local now = os.clock()
	if now < readyAt then
		waiting = now
		return
	end
	waiting = 0
	local index = if last > 0 and now <= readyAt + C.chain then last + 1 else 1
	local s = C.swings[index]
	last = index % #C.swings
	readyAt = now + C.length(index) + (if index == #C.swings then C.finished else 0)
	local dir, target = assisted(character, root, mouseDirection(root))
	face(humanoid, root, dir, target, s.windup + s.cut + 0.12)
	request:FireServer(index, dir, target and target.Parent)
	play(character, index, 0)
	task.delay(s.windup * 0.8, function() -- a step into the blow
		if swordOf(character) and humanoid.FloorMaterial ~= Enum.Material.Air then
			local far = if target then ((target.Position - root.Position) * FLAT).Magnitude else 4
			local step = if far < 3 then 0 else s.step + math.clamp(far - 4, 0, 5) * C.lunge -- never into somebody already close
			root:ApplyImpulse(C.towards(root, dir, target) * step * root.AssemblyMass)
		end
	end)
end

local function hook(tool: Instance)
	if tool:IsA("Tool") then
		tool.Activated:Connect(function()
			if tool.Parent == player.Character then
				slash()
			end
		end)
	end
end
CollectionService:GetInstanceAddedSignal(C.name):Connect(hook)
for _, tool in CollectionService:GetTagged(C.name) do
	hook(tool)
end

-- What everyone sees --------------------------------------------------------------------------------------
local sparks: { { at: Vector3, began: number, size: number, seed: number } } = {}

notify.OnClientEvent:Connect(function(what: string, character: Model?, index: any, a: any, b: any)
	if what == "missed" then
		readyAt += C.missed
		last, waiting = 0, 0
	elseif not character or not character.Parent then
		return
	elseif what == "swing" and character ~= player.Character then
		play(character, index, math.clamp(workspace:GetServerTimeNow() - b, 0, 0.25))
	elseif what == "hit" then
		for _, point in a do
			table.insert(sparks, { at = point, began = os.clock(), size = if index == #C.swings then 3.2 else 2.1, seed = math.random(1, 1e6) })
		end
		if character == player.Character then
			local began, strong = os.clock(), if index == #C.swings then 0.55 else 0.22
			CameraShake.start(function()
				return strong * math.max(1 - (os.clock() - began) / 0.18, 0)
			end)
			task.delay(0.2, CameraShake.stop)
		end
	end
end)

-- The mark of a slash: a crescent along the path of the blade, fat at the front, gone from the back.
local STEPS = 14
local function crescent(fighter: Fighter, swing: Swing, t: number)
	local s = C.swings[swing.index]
	local head = math.clamp((t - s.windup) / s.cut, 0, 1)
	local tail = math.clamp((t - s.windup - 0.05) / (s.cut + 0.09), 0, 1)
	if head <= 0 or tail >= 1 then
		return
	end
	local heavy = swing.index == #C.swings
	local points = {}
	local reach = C.blade[2] - 0.55
	for i = 0, STEPS do
		local share = tail + (head - tail) * i / STEPS
		local pose = poseAt(swing, s.windup + s.cut * math.min(share, 0.999))
		points[i] = (fighter.root.CFrame * C.inRoot(pose) * CFrame.new(reach, 0, 0)).Position
	end
	local function width(i: number): number
		return (if heavy then 1.5 else 1) * (1 - tail) * math.min(head * 1.6, 1) * math.sin(math.pi * (0.06 + 0.8 * (i / STEPS) ^ 1.4))
	end
	for layer = 0, 1 do
		local more = if layer == 0 then 0.16 else 0
		local color = if layer == 0 then INK elseif heavy then GOLD:Lerp(FOAM, 0.55) else FOAM
		for i = 1, STEPS do
			local lap = (points[i] - points[i - 1]) * (0.35 * layer) -- the colour overlaps itself, or ink shows through the joints
			vfx:line(points[i - 1] - lap, points[i] + lap, width(i - 1) + more, width(i) + more, color, 0, 0, layer * 0.25)
		end
	end
end

RunService:BindToRenderStep("Cutlass", Enum.RenderPriority.Camera.Value + 2, function()
	if waiting > 0 and os.clock() >= readyAt then
		if os.clock() - waiting < 0.6 then
			slash()
		end
		waiting = 0
	end
	if turning and (os.clock() > turning.till or turning.humanoid.Health <= 0) then
		stopTurning()
	elseif turning then
		turning.align.CFrame = CFrame.lookAlong(Vector3.zero, C.towards(turning.root, turning.dir, turning.target))
	end
	vfx:begin()
	for _, fighter in fighters do
		local swing = fighter.swing
		if swing then
			local t = os.clock() - swing.at
			if swing.lit then
				swing.lit:update(t)
			end
			crescent(fighter, swing, t)
		end
	end
	for i = #sparks, 1, -1 do
		local spark = sparks[i]
		local t = (os.clock() - spark.began) / 0.2
		if t >= 1 then
			table.remove(sparks, i)
		else
			vfx:star(spark.at, spark.size, t, 9, GOLD, spark.seed)
		end
	end
	vfx:finish()
end)
