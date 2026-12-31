using Godot;

public partial class PlayerController : CharacterBody3D
{
    private const string InteractableGroup = "interactable";
    private const string ToggleLanternAction = "toggle_lantern";

    [Signal]
    public delegate void InteractFocusChangedEventHandler(Node target);

    [Signal]
    public delegate void InteractTriggeredEventHandler(Node target);

    [Export] public float WalkSpeed = 3.0f;
    [Export] public float SprintSpeed = 5.0f;
    [Export] public float JumpVelocity = 3.8f;
    [Export] public float MouseSensitivity = 0.0025f;
    [Export] public float InteractDistance = 2.0f;

    public Node FocusedInteractable { get; private set; }
    public bool IsLanternOn => _pocketLantern != null && _pocketLantern.Visible;

    private Camera3D _camera;
    private RayCast3D _interactRay;
    private OmniLight3D _pocketLantern;
    private float _gravity;
    private float _cameraPitch = 0.0f;

    public override void _Ready()
    {
        _gravity = ProjectSettings.GetSetting("physics/3d/default_gravity").AsSingle();
        _camera = GetNode<Camera3D>("Camera3D");
        _interactRay = GetNode<RayCast3D>("Camera3D/InteractRay");
        _pocketLantern = GetNodeOrNull<OmniLight3D>("Camera3D/PocketLantern");

        _interactRay.TargetPosition = new Vector3(0.0f, 0.0f, -InteractDistance);
        _interactRay.Enabled = true;
        _interactRay.CollideWithAreas = true;

        if (_pocketLantern == null)
        {
            GD.PushWarning("[Player] Node Camera3D/PocketLantern (OmniLight3D) belum dipasang.");
        }
        else
        {
            _pocketLantern.Visible = false;
        }

        if (!InputMap.HasAction(ToggleLanternAction))
        {
            GD.PushWarning($"[Player] Input action '{ToggleLanternAction}' belum ada di Input Map.");
        }

        Input.MouseMode = Input.MouseModeEnum.Captured;
    }

    public override void _UnhandledInput(InputEvent @event)
    {
        if (@event.IsActionPressed("ui_cancel"))
        {
            Input.MouseMode = Input.MouseMode == Input.MouseModeEnum.Captured
                ? Input.MouseModeEnum.Visible
                : Input.MouseModeEnum.Captured;
            return;
        }

        if (Input.MouseMode != Input.MouseModeEnum.Captured)
        {
            return;
        }

        if (@event is InputEventMouseMotion mouseMotion)
        {
            RotateY(-mouseMotion.Relative.X * MouseSensitivity);
            _cameraPitch = Mathf.Clamp(
                _cameraPitch - mouseMotion.Relative.Y * MouseSensitivity,
                Mathf.DegToRad(-85.0f),
                Mathf.DegToRad(85.0f)
            );
            _camera.Rotation = new Vector3(_cameraPitch, 0.0f, 0.0f);
        }

        if (@event.IsActionPressed("interact"))
        {
            TryInteract();
        }
        else if (InputMap.HasAction(ToggleLanternAction) && @event.IsActionPressed(ToggleLanternAction))
        {
            ToggleLantern();
        }
    }

    public override void _PhysicsProcess(double delta)
    {
        float dt = (float)delta;
        Vector3 velocity = Velocity;

        if (!IsOnFloor())
        {
            velocity.Y -= _gravity * dt;
        }

        if (Input.IsActionJustPressed("jump") && IsOnFloor())
        {
            velocity.Y = JumpVelocity;
        }

        float currentSpeed = Input.IsActionPressed("sprint") ? SprintSpeed : WalkSpeed;
        Vector2 inputDir = Input.GetVector("move_left", "move_right", "move_forward", "move_backward");
        Vector3 direction = (Transform.Basis * new Vector3(inputDir.X, 0.0f, inputDir.Y)).Normalized();

        if (direction != Vector3.Zero)
        {
            velocity.X = direction.X * currentSpeed;
            velocity.Z = direction.Z * currentSpeed;
        }
        else
        {
            velocity.X = Mathf.MoveToward(Velocity.X, 0.0f, currentSpeed);
            velocity.Z = Mathf.MoveToward(Velocity.Z, 0.0f, currentSpeed);
        }

        Velocity = velocity;
        MoveAndSlide();
        UpdateInteractFocus();
    }

    public void ToggleLantern()
    {
        if (_pocketLantern == null)
        {
            return;
        }

        _pocketLantern.Visible = !_pocketLantern.Visible;
        GD.Print($"[Lentera] {(_pocketLantern.Visible ? "Menyala" : "Padam")}");
    }

    private void UpdateInteractFocus()
    {
        Node hit = null;
        if (_interactRay.IsColliding() && _interactRay.GetCollider() is Node candidate && candidate.IsInGroup(InteractableGroup))
        {
            hit = candidate;
        }

        if (hit == FocusedInteractable)
        {
            return;
        }

        FocusedInteractable = hit;
        EmitSignal(SignalName.InteractFocusChanged, FocusedInteractable);
    }

    private void TryInteract()
    {
        _interactRay.ForceRaycastUpdate();
        UpdateInteractFocus();

        if (FocusedInteractable != null)
        {
            GD.Print($"[Interaksi] Mengaktifkan: {FocusedInteractable.Name}");
            EmitSignal(SignalName.InteractTriggered, FocusedInteractable);
        }
        else
        {
            GD.Print($"[Interaksi] Tidak ada objek '{InteractableGroup}' dalam jarak {InteractDistance:0.0} m.");
        }
    }
}