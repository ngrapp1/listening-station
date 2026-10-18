// Drives the Plate from the Listening Station engine (Unreal 5 spike, owner
// 17 October 2026): the same WebSocket stream the web face reads
// (ws://127.0.0.1:47800/ws?frames=1), the same motion (a port of
// src/faces/instrument/instrument.ts, arm.ts, motion.ts and gpu/screen.ts),
// the same registry parameters. Parts, geometry and the Lit/Night values are
// set by unreal/scripts/build_level.py.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "LSDriver.generated.h"

class IWebSocket;
class FJsonObject;
class UTexture2D;
class UMaterialInstanceDynamic;

UCLASS()
class STATION_API ALSDriver : public AActor
{
	GENERATED_BODY()

public:
	ALSDriver();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float Dt) override;

	UPROPERTY(EditAnywhere, Category = "Engine") FString EngineUrl = TEXT("ws://127.0.0.1:47800/ws?frames=1");

	// Parts.
	UPROPERTY(EditAnywhere, Category = "Parts") TObjectPtr<AActor> Camera;
	UPROPERTY(EditAnywhere, Category = "Parts") TObjectPtr<AActor> PlatterPivot;
	UPROPERTY(EditAnywhere, Category = "Parts") TObjectPtr<AActor> ArmPivot;
	UPROPERTY(EditAnywhere, Category = "Parts") TObjectPtr<AActor> GelBodyPivot;
	UPROPERTY(EditAnywhere, Category = "Parts") TObjectPtr<AActor> GelCapPivot;
	UPROPERTY(EditAnywhere, Category = "Parts") TArray<TObjectPtr<AActor>> GelMeshes;
	UPROPERTY(EditAnywhere, Category = "Parts") TObjectPtr<AActor> ScreenMesh;
	UPROPERTY(EditAnywhere, Category = "Parts") TObjectPtr<AActor> RingMesh;
	UPROPERTY(EditAnywhere, Category = "Parts") TObjectPtr<AActor> FrostMesh;
	UPROPERTY(EditAnywhere, Category = "Parts") TObjectPtr<AActor> Dome;
	UPROPERTY(EditAnywhere, Category = "Parts") TArray<TObjectPtr<AActor>> KeyLights;      // placed round KeyCentre from light.key_*
	UPROPERTY(EditAnywhere, Category = "Parts") FVector KeyCentre = FVector::ZeroVector;   // the record centre, cm
	UPROPERTY(EditAnywhere, Category = "Parts") TObjectPtr<AActor> FillLight;              // big soft fill for the plate, diffuse only
	UPROPERTY(EditAnywhere, Category = "Parts") TObjectPtr<AActor> GroundMesh;             // the colour ground, tinted from the album art
	UPROPERTY(EditAnywhere, Category = "Parts") TObjectPtr<AActor> ScreenLight;
	UPROPERTY(EditAnywhere, Category = "Parts") TObjectPtr<AActor> GelLight;
	UPROPERTY(EditAnywhere, Category = "Parts") TArray<TObjectPtr<AActor>> RingLights;
	UPROPERTY(EditAnywhere, Category = "Parts") TArray<TObjectPtr<AActor>> RecordMeshes;   // grooved vinyl (per-song groove)

	// Geometry, plinth millimetres (x right, y away from the viewer).
	UPROPERTY(EditAnywhere, Category = "Geometry") float PlinthDMm = 384.f;
	UPROPERTY(EditAnywhere, Category = "Geometry") FVector2D PivotMm = FVector2D(420, 318);
	UPROPERTY(EditAnywhere, Category = "Geometry") FVector2D SpindleMm = FVector2D(190, 194);
	UPROPERTY(EditAnywhere, Category = "Geometry") float ArmLenMm = 268.f;
	UPROPERTY(EditAnywhere, Category = "Geometry") float GrooveOuterMm = 146.f;
	UPROPERTY(EditAnywhere, Category = "Geometry") float GrooveInnerMm = 60.f;
	UPROPERTY(EditAnywhere, Category = "Geometry") float RestDeg = -98.f;      // counter-clockwise from +x
	UPROPERTY(EditAnywhere, Category = "Geometry") float CueMm = 6.f;
	UPROPERTY(EditAnywhere, Category = "Geometry") float GelCoreMm = 90.f;
	UPROPERTY(EditAnywhere, Category = "Geometry") float GelModelFill = 0.62f; // fill the meshes were built at
	UPROPERTY(EditAnywhere, Category = "Geometry") float DisplayWMm = 96.f;
	UPROPERTY(EditAnywhere, Category = "Geometry") float DisplayDMm = 170.f;
	UPROPERTY(EditAnywhere, Category = "Geometry") int32 ScreenPxPerDot = 8;
	UPROPERTY(EditAnywhere, Category = "Geometry") float FramingHalfWidthCm = 39.69f;   // half the framed width at the plinth top
	UPROPERTY(EditAnywhere, Category = "Geometry") float GrooveInnerCutMm = 62.5f;     // groove band the cut spans (mm radius)
	UPROPERTY(EditAnywhere, Category = "Geometry") float GrooveOuterCutMm = 146.f;

	// Light states: X = Night, Y = Lit (design/instrument_model.py STATES).
	UPROPERTY(EditAnywhere, Category = "Light") FVector2D KeyCd = FVector2D(0, 5.5);
	UPROPERTY(EditAnywhere, Category = "Light") FVector2D FillCd = FVector2D(0, 5.5);
	UPROPERTY(EditAnywhere, Category = "Light") FVector2D RingStrength = FVector2D(14, 3);
	UPROPERTY(EditAnywhere, Category = "Light") FVector2D DotsStrength = FVector2D(4, 2);
	UPROPERTY(EditAnywhere, Category = "Light") FVector2D GelStrength = FVector2D(3, 0.3);
	UPROPERTY(EditAnywhere, Category = "Light") FVector2D DomeLevel = FVector2D(0.02, 0.012);
	UPROPERTY(EditAnywhere, Category = "Light") FLinearColor RingNightRgb = FLinearColor(1.f, 0.42f, 0.12f);
	UPROPERTY(EditAnywhere, Category = "Light") FLinearColor RingLitRgb = FLinearColor(1.f, 0.97f, 0.92f);
	UPROPERTY(EditAnywhere, Category = "Light") FLinearColor GelRgb = FLinearColor(1.f, 0.42f, 0.12f);
	UPROPERTY(EditAnywhere, Category = "Light") float FrostShare = 0.25f;      // frosted face vs the emitter under it
	UPROPERTY(EditAnywhere, Category = "Light") float RingLightShare = 0.125f; // each ring point light vs the ring
	UPROPERTY(EditAnywhere, Category = "Light") float LightGain = 1.f;

private:
	// Engine link.
	TSharedPtr<IWebSocket> Socket;
	float ReconnectIn = 0.f;
	void Connect();
	void OnMessage(const FString& Msg);
	void ApplyValues(const TSharedPtr<FJsonObject>& Values);
	void ApplyMedia(const TSharedPtr<FJsonObject>& Media);
	float Num(const FString& Id, float Fallback) const;
	TMap<FString, float> Params;
	FString LightState = TEXT("night");

	// What the engine reports.
	bool bAvailable = false, bPlaying = false;
	float Duration = 0.f, Position = 0.f, EnginePosition = 0.f, RmsDb = -120.f;
	FString Title, Artist;

	// Motion state.
	float PlatterAngle = 0.f, Omega = 0.f;
	float ArmX = 0.f, ArmV = 0.f, Lift = 0.f, SimAcc = 0.f;
	float LightX = 0.f, LightV = 0.f;
	float Meter = 0.f;
	FVector ArmBase, GelCapBase;
	bool bArmInit = false;

	// Screen.
	UPROPERTY() TObjectPtr<UTexture2D> ScreenTex;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> ScreenMat;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> RingMat;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> FrostMat;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> GelMat;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> RecordMats;
	FString PressedFor;          // the song the record's groove was last cut for
	void PressRecord();
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> DomeMat;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> GroundMat;
	FLinearColor ArtColor = FLinearColor(-1, 0, 0), GroundNow = FLinearColor(-1, 0, 0);   // ArtColor: HSV of the cover (R < 0: none)
	FString ArtHash;
	void ReadArt(const TSharedPtr<FJsonObject>& M);
	TArray<uint8> Lit;
	FString LastScreenKey, LastLine;
	float Scroll = 0.f, ScreenClock = 0.f, ScreenLitShare = 0.f;
	int32 Cols = 26, Rows = 46;
	void DrawScreen(float Dt);

	void ArmTargets(float& Target, float& Rest, float& Travel) const;

	// Renderer settings from the registry (render.*), applied as console
	// variables when they change; the idle cap once all motion has settled.
	TMap<FString, float> Applied;
	int32 AppliedKeyShadow = -1;
	void SetCVar(const TCHAR* Name, float Value);
	void ApplyRender(bool bIdle);
	float AppliedCameraDistance = -1.f;
	void ApplyCamera();

	// Reference frames: the engine's "capture" event asks the face for its
	// rendered frame; it is sent back as frame_png (src/main.ts sendCapture).
	FString PendingCapture;
	int32 NextReq = 1;
	void OnScreenshot(int32 W, int32 H, const TArray<FColor>& Pixels);

	// Frame bursts for visual debugging (system.capture_burst): each change
	// saves the next BurstFrames frames to Saved/Bursts, compressed off the
	// game thread so capturing does not disturb the frames captured.
	int32 BurstLeft = 0, BurstIndex = 0, BurstId = -1;
	static constexpr int32 BurstFrames = 12;

	// Keys (letter keys only, never function keys): F full screen, Esc leaves
	// it, L Lit/Night (through the engine, like the panel), S reference frame.
	void ToggleFullscreen();
	void LeaveFullscreen();
	void ToggleLight();
	void SaveFrame();
	void SendCmd(const FString& Json);

	// Live measurements for the engine (the web face's "stats" command): frame
	// and GPU times over the last second.
	TArray<float> FrameMs, GpuMs;
	float StatsClock = 0.f;
	int64 StatFrames = 0, StatDropped = 0;
	void ReportStats(float Dt);
};
