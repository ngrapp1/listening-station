#include "LSDriver.h"

#include "Components/LightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "HAL/IConsoleManager.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/Light.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "ImageUtils.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "Modules/ModuleManager.h"
#include "Async/Async.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/Base64.h"
#include "UnrealClient.h"
#include "GameFramework/GameUserSettings.h"
#include "Kismet/KismetSystemLibrary.h"
#include "GameFramework/PlayerController.h"
#include "Components/InputComponent.h"
#include "InputCoreTypes.h"
#include "IWebSocket.h"
#include "RHI.h"
#include "UnrealClient.h"
#include "Engine/GameViewportClient.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "WebSocketsModule.h"

namespace
{
// The display's largest native mode of the desktop's shape (the desktop
// resolution is scaled by Windows display scaling, e.g. 3072 x 1728 for 4K
// at 125 %).
FIntPoint NativeResolution(UGameUserSettings* S)
{
	TArray<FIntPoint> Modes;
	FIntPoint Best = S->GetDesktopResolution();
	if (UKismetSystemLibrary::GetSupportedFullscreenResolutions(Modes))
		for (const FIntPoint& M : Modes)
			// Same shape as the desktop (TVs also offer 4096 x 2160 cinema 4K).
			if ((int64)M.X * Best.Y == (int64)M.Y * Best.X && (int64)M.X * M.Y > (int64)Best.X * Best.Y) Best = M;
	return Best;
}

// Beyond this gap between our track position and the engine's, jump.
constexpr float PositionJumpS = 0.5f;

// 5 x 7 glyphs, row-major, '1' lit (src/gpu/screen.ts).
const TMap<TCHAR, const char*>& Glyphs()
{
	static const TMap<TCHAR, const char*> F5 = {
		{' ', "00000000000000000000000000000000000"},
		{'A', "01110100011000111111100011000110001"}, {'B', "11110100011000111110100011000111110"}, {'C', "01110100011000010000100001000101110"},
		{'D', "11110100011000110001100011000111110"}, {'E', "11111100001000011110100001000011111"}, {'F', "11111100001000011110100001000010000"},
		{'G', "01110100011000010111100011000101111"}, {'H', "10001100011000111111100011000110001"}, {'I', "01110001000010000100001000010001110"},
		{'J', "00111000100001000010000101001001100"}, {'K', "10001100101010011000101001001010001"}, {'L', "10000100001000010000100001000011111"},
		{'M', "10001110111010110101100011000110001"}, {'N', "10001100011100110101100111000110001"}, {'O', "01110100011000110001100011000101110"},
		{'P', "11110100011000111110100001000010000"}, {'Q', "01110100011000110001101011001001101"}, {'R', "11110100011000111110101001001010001"},
		{'S', "01111100001000001110000010000111110"}, {'T', "11111001000010000100001000010000100"}, {'U', "10001100011000110001100011000101110"},
		{'V', "10001100011000110001100010101000100"}, {'W', "10001100011000110101101011010101010"}, {'X', "10001100010101000100010101000110001"},
		{'Y', "10001100010101000100001000010000100"}, {'Z', "11111000010001000100010001000011111"},
		{'0', "01110100011001110101110011000101110"}, {'1', "00100011000010000100001000010001110"}, {'2', "01110100010000100010001000100011111"},
		{'3', "11111000100010000010000011000101110"}, {'4', "00010001100101010010111110001000010"}, {'5', "11111100001111000001000011000101110"},
		{'6', "00110010001000011110100011000101110"}, {'7', "11111000010001000100010000100001000"}, {'8', "01110100011000101110100011000101110"},
		{'9', "01110100011000101111000010001001100"}, {':', "00000011000110000000011000110000000"}, {'-', "00000000000000011111000000000000000"},
		{'.', "00000000000000000000000000110001100"}, {'\'', "00100001000100000000000000000000000"}, {'&', "01100100101010001000101011001001101"},
		{'/', "00000000010001000100010001000000000"}, {'!', "00100001000010000100001000000000100"}, {'?', "01110100010000100010001000000000100"},
	};
	return F5;
}
constexpr int32 Adv = 6;

int32 TextCols(const FString& S)
{
	int32 W = 0;
	for (TCHAR C : S) W += C == ':' ? 3 : Adv;
	return W;
}

FString FmtTime(float S)
{
	const int32 T = FMath::Max(0, FMath::RoundToInt(S));
	return FString::Printf(TEXT("%d:%02d"), T / 60, T % 60);
}

struct FPt { double X, Y; };

// Stylus of a pivoted arm on the groove of radius R (src/faces/instrument/arm.ts).
bool StylusAt(FPt P, FPt S, double Len, double R, FPt& Out)
{
	const double Dx = S.X - P.X, Dy = S.Y - P.Y, D = FMath::Sqrt(Dx * Dx + Dy * Dy);
	if (D == 0) return false;
	const double A = (Len * Len - R * R + D * D) / (2 * D), H2 = Len * Len - A * A;
	if (H2 < 0) return false;
	const double H = FMath::Sqrt(H2);
	Out = {P.X + (A * Dx + H * Dy) / D, P.Y + (A * Dy - H * Dx) / D};
	return true;
}

UStaticMeshComponent* MeshOf(AActor* A)
{
	AStaticMeshActor* S = Cast<AStaticMeshActor>(A);
	return S ? S->GetStaticMeshComponent() : nullptr;
}

ULightComponent* LightOf(AActor* A)
{
	ALight* L = Cast<ALight>(A);
	return L ? L->GetLightComponent() : nullptr;
}

UMaterialInstanceDynamic* Dynamic(AActor* A)
{
	UStaticMeshComponent* M = MeshOf(A);
	return M ? M->CreateAndSetMaterialInstanceDynamic(0) : nullptr;
}
}

ALSDriver::ALSDriver()
{
	PrimaryActorTick.bCanEverTick = true;
}

void ALSDriver::BeginPlay()
{
	Super::BeginPlay();
	// The view is the TV camera, never the default pawn's.
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController(); PC && Camera)
	{
		PC->SetViewTarget(Camera);
		if (APawn* Pawn = PC->GetPawn()) Pawn->SetActorHiddenInGame(true);
		EnableInput(PC);
		InputComponent->BindKey(EKeys::F, IE_Pressed, this, &ALSDriver::ToggleFullscreen);
		InputComponent->BindKey(EKeys::Escape, IE_Pressed, this, &ALSDriver::LeaveFullscreen);
		InputComponent->BindKey(EKeys::L, IE_Pressed, this, &ALSDriver::ToggleLight);
		InputComponent->BindKey(EKeys::S, IE_Pressed, this, &ALSDriver::SaveFrame);
		PC->bShowMouseCursor = false;
	}
	// Start in true (exclusive) full screen at the desktop resolution, unless
	// launched -windowed (development, measurements).
	if (!FParse::Param(FCommandLine::Get(), TEXT("windowed")) && GEngine && GEngine->GetGameUserSettings())
	{
		UGameUserSettings* S = GEngine->GetGameUserSettings();
		S->SetScreenResolution(NativeResolution(S));
		S->SetFullscreenMode(EWindowMode::Fullscreen);
		S->ApplySettings(false);
	}
	if (ArmPivot) ArmBase = ArmPivot->GetActorLocation();
	if (GelCapPivot) GelCapBase = GelCapPivot->GetActorLocation();
	ScreenMat = Dynamic(ScreenMesh);
	RingMat = Dynamic(RingMesh);
	FrostMat = Dynamic(FrostMesh);
	DomeMat = Dynamic(Dome);
	GroundMat = Dynamic(GroundMesh);
	if (GelMeshes.Num())
	{
		GelMat = Dynamic(GelMeshes[0]);
		for (AActor* G : GelMeshes)
			if (UStaticMeshComponent* M = MeshOf(G)) M->SetMaterial(0, GelMat);
	}
	for (AActor* R : RecordMeshes)
		if (UMaterialInstanceDynamic* M = Dynamic(R)) RecordMats.Add(M);
	float Target, Rest, Travel;
	ArmTargets(Target, Rest, Travel);
	ArmX = Rest;
	UGameViewportClient::OnScreenshotCaptured().AddUObject(this, &ALSDriver::OnScreenshot);
	Connect();
}

void ALSDriver::EndPlay(const EEndPlayReason::Type Reason)
{
	UGameViewportClient::OnScreenshotCaptured().RemoveAll(this);
	if (Socket)
	{
		Socket->OnClosed().Clear();
		Socket->Close();
		Socket.Reset();
	}
	Super::EndPlay(Reason);
}

void ALSDriver::Connect()
{
	if (!FModuleManager::Get().IsModuleLoaded("WebSockets")) FModuleManager::Get().LoadModule("WebSockets");
	Socket = FWebSocketsModule::Get().CreateWebSocket(EngineUrl, TEXT(""));
	Socket->OnMessage().AddUObject(this, &ALSDriver::OnMessage);
	// Always ready: reconnect quietly if the engine is not up or restarts.
	Socket->OnClosed().AddLambda([this](int32, const FString&, bool) { ReconnectIn = 1.f; });
	Socket->OnConnectionError().AddLambda([this](const FString& Err) {
		UE_LOG(LogTemp, Log, TEXT("LS engine: %s"), *Err);
		ReconnectIn = 1.f;
	});
	Socket->Connect();
}

float ALSDriver::Num(const FString& Id, float Fallback) const
{
	const float* V = Params.Find(Id);
	return V ? *V : Fallback;
}

void ALSDriver::ApplyValues(const TSharedPtr<FJsonObject>& Values)
{
	if (!Values) return;
	for (const auto& KV : Values->Values)
	{
		// By JSON type: Unreal's string values also answer TryGetBool.
		const FString Key(KV.Key);
		switch (KV.Value->Type)
		{
		case EJson::Number: Params.Add(Key, (float)KV.Value->AsNumber()); break;
		case EJson::Boolean: Params.Add(Key, KV.Value->AsBool() ? 1.f : 0.f); break;
		case EJson::String: if (Key == TEXT("light.state")) LightState = KV.Value->AsString(); break;
		default: break;
		}
	}
}

void ALSDriver::ApplyMedia(const TSharedPtr<FJsonObject>& M)
{
	if (!M) return;
	bAvailable = M->GetBoolField(TEXT("available"));
	Title = M->GetStringField(TEXT("title"));
	Artist = M->GetStringField(TEXT("artist"));
	Duration = bAvailable ? M->GetNumberField(TEXT("duration_s")) : 0.f;
	PressRecord();
	ReadArt(M);
}

// The ground takes its colour from the album art (owner, 18 October 2026): the
// cover's most present saturated hue, weighted by saturation and brightness,
// greys ignored. ArtColor holds it as HSV (R < 0: no colour in this cover).
void ALSDriver::ReadArt(const TSharedPtr<FJsonObject>& M)
{
	const TSharedPtr<FJsonObject>* Art = nullptr;
	if (!M->TryGetObjectField(TEXT("artwork"), Art) || !Art || !(*Art).IsValid())
	{
		ArtHash.Reset(), ArtColor = FLinearColor(-1, 0, 0);
		return;
	}
	const FString Hash = (*Art)->GetStringField(TEXT("hash"));
	if (Hash == ArtHash) return;
	ArtHash = Hash, ArtColor = FLinearColor(-1, 0, 0);
	TArray<uint8> Bytes;
	if (!FBase64::Decode((*Art)->GetStringField(TEXT("b64")), Bytes)) return;
	IImageWrapperModule& IW = FModuleManager::LoadModuleChecked<IImageWrapperModule>(TEXT("ImageWrapper"));
	const EImageFormat Fmt = IW.DetectImageFormat(Bytes.GetData(), Bytes.Num());
	TSharedPtr<IImageWrapper> W = Fmt == EImageFormat::Invalid ? nullptr : IW.CreateImageWrapper(Fmt);
	TArray<uint8> Raw;
	if (!W || !W->SetCompressed(Bytes.GetData(), Bytes.Num()) || !W->GetRaw(ERGBFormat::BGRA, 8, Raw)) return;
	const int32 N = Raw.Num() / 4, Step = FMath::Max(1, N / 4096);       // ~4k samples
	float Bin[24] = {}, BinS[24] = {}, BinX[24] = {}, BinY[24] = {};
	for (int32 i = 0; i < N; i += Step)
	{
		const FLinearColor Hsv = FLinearColor(Raw[i * 4 + 2] / 255.f, Raw[i * 4 + 1] / 255.f, Raw[i * 4] / 255.f).LinearRGBToHSV();
		if (Hsv.G < 0.25f || Hsv.B < 0.2f) continue;                        // greys and near-black
		const float Wt = Hsv.G * Hsv.B;
		const int32 B = FMath::Clamp((int32)(Hsv.R / 15.f), 0, 23);
		Bin[B] += Wt, BinS[B] += Hsv.G * Wt;
		BinX[B] += FMath::Cos(FMath::DegreesToRadians(Hsv.R)) * Wt, BinY[B] += FMath::Sin(FMath::DegreesToRadians(Hsv.R)) * Wt;
	}
	int32 Best = 0;
	for (int32 b = 1; b < 24; ++b) if (Bin[b] > Bin[Best]) Best = b;
	if (Bin[Best] <= 0.f) return;
	const float Hue = FMath::Fmod(FMath::RadiansToDegrees(FMath::Atan2(BinY[Best], BinX[Best])) + 360.f, 360.f);
	ArtColor = FLinearColor(Hue, BinS[Best] / Bin[Best], 1.f);
	UE_LOG(LogTemp, Log, TEXT("LS art colour: hue %.0f sat %.2f (%s)"), Hue, ArtColor.G, *Title);
}

// Every song presses its own record (owner, 18 October 2026): the groove's
// pitch is the cut for this track's length across the groove band (as a
// lathe would: one track spans the record), and the loudness banding comes
// from a seed hashed from the title and artist (the same song, the same record).
void ALSDriver::PressRecord()
{
	const FString Key = Title + TEXT("|") + Artist;
	const FString Pressed = Key + FString::Printf(TEXT("|%d"), FMath::RoundToInt(Duration));   // re-cut once the length arrives
	if (Pressed == PressedFor || RecordMats.Num() == 0) return;
	PressedFor = Pressed;
	const float Seed = (GetTypeHash(Key) % 100003) / 100003.f;
	const float Revs = Duration * Num(TEXT("motion.platter_rpm"), 33.333f) / 60.f;
	const float Pitch = Revs > 1.f ? (GrooveOuterCutMm - GrooveInnerCutMm) / Revs : 0.1f;
	for (UMaterialInstanceDynamic* M : RecordMats)
	{
		M->SetScalarParameterValue(TEXT("GrooveSeed"), Seed);
		M->SetScalarParameterValue(TEXT("GroovePitch"), FMath::Clamp(Pitch, 0.05f, 2.f));
	}
	UE_LOG(LogTemp, Log, TEXT("LS record pressed for \"%s\": seed %.4f, pitch %.3f mm"), *Key, Seed, Pitch);
}

void ALSDriver::OnMessage(const FString& Msg)
{
	TSharedPtr<FJsonObject> J;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Msg), J) || !J) return;
	const FString Type = J->GetStringField(TEXT("type"));
	if (Type == TEXT("frame"))
	{
		bPlaying = J->GetBoolField(TEXT("playing"));
		EnginePosition = J->GetNumberField(TEXT("position_s"));
		if (FMath::Abs(EnginePosition - Position) > PositionJumpS) Position = EnginePosition;
		const TSharedPtr<FJsonObject>* Level;
		if (J->TryGetObjectField(TEXT("level"), Level))
		{
			RmsDb = -120.f;
			for (const TSharedPtr<FJsonValue>& V : (*Level)->GetArrayField(TEXT("rms_dbfs")))
				if (V->Type == EJson::Number) RmsDb = FMath::Max(RmsDb, (float)V->AsNumber());
		}
	}
	else if (Type == TEXT("hello"))
	{
		const TSharedPtr<FJsonObject> B = J->GetObjectField(TEXT("bootstrap"));
		ApplyValues(B->GetObjectField(TEXT("values")));
		ApplyMedia(B->GetObjectField(TEXT("media")));
		UE_LOG(LogTemp, Log, TEXT("LS engine connected: %d params, \"%s\""), Params.Num(), *Title);
	}
	else if (Type == TEXT("capture"))
	{
		PendingCapture = J->GetStringField(TEXT("name"));
		FScreenshotRequest::RequestScreenshot(false);
	}
	else if (Type == TEXT("params")) ApplyValues(J->GetObjectField(TEXT("values")));
	else if (Type == TEXT("media")) ApplyMedia(J->GetObjectField(TEXT("media")));
}

// Arm target and rest as screen angles (radians, clockwise, y down), and the
// stylus travel per radian in plinth-depth units (instrument.ts armTarget).
void ALSDriver::ArmTargets(float& Target, float& Rest, float& Travel) const
{
	const double D = PlinthDMm;
	const FPt P = {PivotMm.X / D, (D - PivotMm.Y) / D}, S = {SpindleMm.X / D, (D - SpindleMm.Y) / D};
	const double Len = ArmLenMm / D;
	Rest = -FMath::DegreesToRadians(RestDeg);
	Travel = Len;
	Target = Rest;
	if (bAvailable)
	{
		const double Frac = Duration > 0 ? FMath::Clamp(Position / Duration, 0.0, 1.0) : 0.0;
		const double R = (GrooveOuterMm - Frac * (GrooveOuterMm - GrooveInnerMm)) / D;
		FPt T;
		if (StylusAt(P, S, Len, R, T)) Target = FMath::Atan2(T.Y - P.Y, T.X - P.X);
	}
}

void ALSDriver::Tick(float Dt)
{
	Super::Tick(Dt);
	if (ReconnectIn > 0 && (ReconnectIn -= Dt) <= 0) Connect();

	// Track position on our clock, slewed toward the engine's.
	if (bPlaying) Position += Dt;
	Position += (EnginePosition - Position) * (1 - FMath::Exp(-Dt / Num(TEXT("motion.clock_lock_s"), 2.f)));

	// Platter: spins up in spinup_s, coasts down in coast_s (motion.ts Platter).
	const float Rate = Num(TEXT("motion.platter_rpm"), 33.333f) * 2 * PI / 60;
	const float Want = bPlaying ? Rate : 0.f;
	const float Acc = Rate / (Want > Omega ? Num(TEXT("motion.spinup_s"), 0.8f) : Num(TEXT("motion.coast_s"), 3.f));
	Omega = Want > Omega ? FMath::Min(Want, Omega + Acc * Dt) : FMath::Max(Want, Omega - Acc * Dt);
	PlatterAngle = FMath::Fmod(PlatterAngle + Omega * Dt, 2 * PI);
	// Clockwise seen from above is +yaw in Unreal (y points toward the viewer).
	if (PlatterPivot) PlatterPivot->SetActorRotation(FRotator(0, FMath::RadiansToDegrees(PlatterAngle), 0));
	ApplyCamera();

	// Arm on a spring, lifted on the cue while paused or seeking (arm.ts Tonearm);
	// the light level on a critically damped spring.
	float Target, Rest, Travel;
	ArmTargets(Target, Rest, Travel);
	const bool bWantLift = bAvailable ? !bPlaying : false;
	const float SimDt = 1.f / Num(TEXT("motion.sim_rate_hz"), 480.f);
	const float ArmW = 2 * PI * Num(TEXT("motion.arm_freq_hz"), 0.6f), ArmZ = Num(TEXT("motion.arm_damping"), 1.f);
	const float LightW = 4.74f / Num(TEXT("light.transition_s"), 4.f);
	const float LightWant = LightState == TEXT("lit") ? 1.f : 0.f;
	for (SimAcc += Dt; SimAcc >= SimDt; SimAcc -= SimDt)
	{
		const bool bFar = FMath::Abs(Target - ArmX) * Travel > Num(TEXT("motion.arm_seek"), 0.012f);
		const float Goal = bWantLift || bFar ? 1.f : 0.f;
		const float Tau = Goal > Lift ? Num(TEXT("motion.arm_raise_s"), 0.35f) : Num(TEXT("motion.arm_lower_s"), 1.6f);
		Lift += (Goal - Lift) * (1 - FMath::Exp(-SimDt / Tau));
		if (!bFar || Lift >= Num(TEXT("motion.arm_swing_lift"), 0.85f))
		{
			ArmV += (ArmW * ArmW * (Target - ArmX) - 2 * ArmZ * ArmW * ArmV) * SimDt;
			ArmX += ArmV * SimDt;
		}
		else ArmV = 0;
		LightV += (LightW * LightW * (LightWant - LightX) - 2 * LightW * LightV) * SimDt;
		LightX += LightV * SimDt;
	}
	if (ArmPivot)
	{
		ArmPivot->SetActorLocation(ArmBase + FVector(0, 0, CueMm / 10 * Lift));
		ArmPivot->SetActorRotation(FRotator(0, FMath::RadiansToDegrees(ArmX), 0));
	}
	const float L = FMath::Clamp(LightX, 0.f, 1.f);
	auto Mix = [L](FVector2D V) { return FMath::Lerp((float)V.X, (float)V.Y, L); };

	// Gel meter: RMS from floor to ceiling, its own attack and release.
	const float Floor = Num(TEXT("motion.meter_floor_db"), -42.f);
	const float MeterWant = bPlaying ? FMath::Clamp((RmsDb - Floor) / (Num(TEXT("motion.meter_ceiling_db"), -8.f) - Floor), 0.f, 1.f) : 0.f;
	const float MTau = MeterWant > Meter ? Num(TEXT("motion.meter_attack_s"), 0.08f) : Num(TEXT("motion.meter_release_s"), 0.7f);
	Meter += (MeterWant - Meter) * (1 - FMath::Exp(-Dt / MTau));
	const float Fill = FMath::Max(Meter, 0.002f);
	if (GelBodyPivot) GelBodyPivot->SetActorScale3D(FVector(Fill / GelModelFill, 1, 1));
	if (GelCapPivot) GelCapPivot->SetActorLocation(GelCapBase + FVector(GelCoreMm * (Fill - GelModelFill) / 10, 0, 0));
	if (UPointLightComponent* G = Cast<UPointLightComponent>(LightOf(GelLight)))
	{
		const FVector Left = GelBodyPivot ? GelBodyPivot->GetActorLocation() : GelLight->GetActorLocation();
		GelLight->SetActorLocation(FVector(Left.X + GelCoreMm * Fill / 20, Left.Y, Left.Z));
		G->SetSourceLength(GelCoreMm * Fill / 10);
		G->SetIntensity(Mix(GelStrength) * LightGain);
		G->SetLightColor(GelRgb);
	}
	if (GelMat)
	{
		GelMat->SetScalarParameterValue(TEXT("Strength"), Mix(GelStrength));
		GelMat->SetVectorParameterValue(TEXT("Color"), GelRgb);
	}

	// Ring, key and room by light level.
	const FLinearColor RingRgb = FMath::Lerp(RingNightRgb, RingLitRgb, L);
	const float Ring = Mix(RingStrength);
	if (RingMat) RingMat->SetScalarParameterValue(TEXT("Strength"), Ring), RingMat->SetVectorParameterValue(TEXT("Color"), RingRgb);
	if (FrostMat) FrostMat->SetScalarParameterValue(TEXT("Strength"), Ring * FrostShare), FrostMat->SetVectorParameterValue(TEXT("Color"), RingRgb);
	for (AActor* A : RingLights)
		if (ULightComponent* C = LightOf(A)) C->SetIntensity(Ring * RingLightShare * LightGain), C->SetLightColor(RingRgb);
	// Key lights: a few soft points round the record, sharing elevation and
	// distance, spread either side of a centre azimuth (light.key_*). Small
	// sources draw the record's radial bowtie; one huge key smeared it grey.
	const int32 NK = KeyLights.Num();
	const float KAz = Num(TEXT("light.key_azimuth_deg"), -90.f), KSep = Num(TEXT("light.key_separation_deg"), 120.f);
	const float KEl = FMath::DegreesToRadians(Num(TEXT("light.key_elevation_deg"), 35.f)), KDist = Num(TEXT("light.key_distance_cm"), 80.f);
	const float KSize = Num(TEXT("light.key_size_cm"), 20.f), KCd = Mix(KeyCd) * Num(TEXT("light.key_gain"), 1.f);
	for (int32 i = 0; i < NK; ++i)
	{
		ULightComponent* K = LightOf(KeyLights[i]);
		if (!K) continue;
		const float Az = FMath::DegreesToRadians(KAz + (NK > 1 ? KSep * (i / float(NK - 1) - 0.5f) : 0.f));
		const FVector P = KeyCentre + KDist * FVector(FMath::Cos(KEl) * FMath::Cos(Az), FMath::Cos(KEl) * FMath::Sin(Az), FMath::Sin(KEl));
		if (!KeyLights[i]->GetActorLocation().Equals(P, 0.01f)) KeyLights[i]->SetActorLocation(P);
		if (UPointLightComponent* PL = Cast<UPointLightComponent>(K); PL && PL->SourceRadius != KSize) PL->SetSourceRadius(KSize);
		K->SetIntensity(KCd), K->SetVisibility(L > 0.001f);
	}
	// Fill: the old big soft key, lighting the plate without a highlight on the
	// record (black vinyl barely reflects diffuse light): light.fill_*.
	if (ULightComponent* F = LightOf(FillLight))
	{
		F->SetIntensity(Mix(FillCd) * Num(TEXT("light.fill_gain"), 0.35f)), F->SetVisibility(L > 0.001f);
		const float Spec = Num(TEXT("light.fill_specular"), 0.f);
		if (F->SpecularScale != Spec) F->SetSpecularScale(Spec);
		const bool bShadow = Num(TEXT("light.fill_shadows"), 0.f) > 0.5f;    // its soft shadows cost ~3 ms
		if (F->CastShadows != bShadow) F->SetCastShadows(bShadow);
	}
	// Colour ground: the album art's hue (light.ground_*), eased on track change.
	if (GroundMat)
	{
		const bool bArt = Num(TEXT("light.ground_from_art"), 1.f) > 0.5f && ArtColor.R >= 0.f;
		const float Hue = bArt ? ArtColor.R : Num(TEXT("light.ground_fallback_hue_deg"), 18.f);
		const float Sat = FMath::Max(bArt ? ArtColor.G : 1.f, Num(TEXT("light.ground_saturation"), 0.85f));
		const FLinearColor Srgb = FLinearColor(Hue, FMath::Min(Sat, 1.f), Num(TEXT("light.ground_value"), 0.85f)).HSVToLinearRGB();
		const FLinearColor GroundWant = FLinearColor::FromSRGBColor(Srgb.ToFColor(false));
		const float A = GroundNow.R < 0.f ? 1.f : 1.f - FMath::Exp(-Dt / FMath::Max(Num(TEXT("light.ground_transition_s"), 2.f), 0.01f));
		GroundNow = GroundNow.R < 0.f ? GroundWant : FMath::Lerp(GroundNow, GroundWant, A);
		GroundMat->SetVectorParameterValue(TEXT("BaseColor"), GroundNow);
	}
	if (DomeMat)
	{
		// room ambient from the registry (light.room_*), else the level's values
		const float W = Mix(FVector2D(Num(TEXT("light.room_night"), DomeLevel.X), Num(TEXT("light.room_lit"), DomeLevel.Y)));
		DomeMat->SetVectorParameterValue(TEXT("Color"), FLinearColor(W, W, W));
	}

	const bool bSettled = !bPlaying && Omega == 0 && FMath::Abs((bWantLift ? 1.f : 0.f) - Lift) < 0.01f
		&& FMath::Abs(ArmV) < 1e-3f && FMath::Abs(LightWant - LightX) < 1e-3f && Meter < 1e-3f;
	ApplyRender(bSettled);

	const int32 Burst = (int32)Num(TEXT("system.capture_burst"), 0);
	if (BurstId < 0) BurstId = Burst;                     // the value at connect is not a request
	else if (Burst != BurstId) { BurstId = Burst; BurstLeft = BurstFrames; BurstIndex = 0; }
	if (BurstLeft > 0) FScreenshotRequest::RequestScreenshot(false);

	ReportStats(Dt);

	// Screen: the dot matrix, and the light it throws in proportion to its lit dots.
	DrawScreen(Dt);
	const float Dots = Mix(DotsStrength);
	if (ScreenMat) ScreenMat->SetScalarParameterValue(TEXT("Strength"), Dots);
	if (ULightComponent* S = LightOf(ScreenLight)) S->SetIntensity(Dots * ScreenLitShare * LightGain);
}

// The Plate's display (src/gpu/screen.ts): play or pause mark, title and
// artist scrolling, elapsed time (blinking while paused), progress, speed.
void ALSDriver::DrawScreen(float Dt)
{
	Cols = FMath::Max(8, FMath::RoundToInt(Num(TEXT("display.dot_cols"), 26)));
	const int32 Px = ScreenPxPerDot;
	const int32 W = Cols * Px, H = FMath::RoundToInt(DisplayDMm / DisplayWMm * W);
	Rows = H / Px;
	Lit.SetNumZeroed(Cols * Rows);
	FMemory::Memzero(Lit.GetData(), Lit.Num());
	auto Set = [this](int32 C, int32 R) { if (C >= 0 && C < Cols && R >= 0 && R < Rows) Lit[R * Cols + C] = 1; };
	auto Stamp = [&](const FString& S, int32 C0, int32 R0) {
		int32 C = C0;
		for (TCHAR Ch : S)
		{
			const char* const* G = Glyphs().Find(Ch);
			const char* Gl = G ? *G : Glyphs()[' '];
			const bool bNarrow = Ch == ':';
			for (int32 R = 0; R < 7; R++)
				for (int32 K = 0; K < 5; K++)
					if (Gl[R * 5 + K] == '1') Set(C + K - (bNarrow ? 1 : 0), R0 + R);
			C += bNarrow ? 3 : Adv;
		}
	};
	auto Centred = [&](const FString& S, int32 R0) { Stamp(S, FMath::RoundToInt((Cols - TextCols(S) + 1) / 2.f), R0); };

	const float Rad = Cols / 2.f;
	const int32 Top = FMath::RoundToInt(Rad), Bottom = Rows - FMath::RoundToInt(Rad);
	ScreenClock += Dt;
	const int32 Mr = FMath::RoundToInt(Rad / 2) - 3, Mc = FMath::RoundToInt(Cols / 2.f) - 3;
	if (bPlaying)
		for (int32 R = 0; R < 7; R++)
			for (int32 K = 0; K <= FMath::Min(R, 6 - R); K++) Set(Mc + K + 1, Mr + R);
	else
		for (int32 R = 0; R < 7; R++)
			for (int32 K : {1, 2, 4, 5}) Set(Mc + K, Mr + R);

	FString Line = Title;
	if (!Artist.IsEmpty()) Line = Line.IsEmpty() ? Artist : Line + TEXT(" - ") + Artist;
	Line = bAvailable ? Line.ToUpper() : FString();
	if (Line != LastLine) LastLine = Line, Scroll = 0;
	const int32 Span = TextCols(Line);
	if (Span <= Cols) Centred(Line, Top);
	else
	{
		const int32 Gap = Adv * 3;
		Scroll = FMath::Fmod(Scroll + Dt * Num(TEXT("display.marquee_cols_per_s"), 5), (float)(Span + Gap));
		const int32 X = -FMath::FloorToInt(Scroll);
		Stamp(Line, X, Top);
		Stamp(Line, X + Span + Gap, Top);
	}
	const float Blink = Num(TEXT("display.blink_s"), 1);
	if ((bPlaying || FMath::Fmod(ScreenClock, Blink) < Blink / 2) && (Duration > 0 || bPlaying)) Centred(FmtTime(Position), Top + 9);
	const float Frac = Duration > 0 ? FMath::Min(1.f, Position / Duration) : 0.f;
	for (int32 K = 0; K < FMath::RoundToInt((Cols - 4) * Frac); K++) Set(2 + K, Top + 18);
	Centred(FString::FromInt(FMath::FloorToInt(Num(TEXT("motion.platter_rpm"), 33.333f))), Bottom + 2);

	const float FillR = Num(TEXT("display.dot_fill"), 0.68f), Off = Num(TEXT("display.dot_off_luma"), 0.08f);
	int32 On = 0;
	for (uint8 B : Lit) On += B;
	const int32 N = Cols * Rows;
	ScreenLitShare = (On + Off * (N - On)) / (float)N * PI * FillR * FillR / 4;

	// Redraw the texture only when the pattern or its look changed.
	FString Key = FString::Printf(TEXT("%d:%d:%.3f:%.3f:"), W, H, FillR, Off);
	Key.Reserve(Key.Len() + N);
	for (uint8 B : Lit) Key.AppendChar(B ? '1' : '0');
	if (Key == LastScreenKey && ScreenTex) return;
	LastScreenKey = Key;
	if (!ScreenTex || ScreenTex->GetSizeX() != W || ScreenTex->GetSizeY() != H)
	{
		ScreenTex = UTexture2D::CreateTransient(W, H, PF_B8G8R8A8);
		ScreenTex->SRGB = true;
		ScreenTex->UpdateResource();
		if (ScreenMat) ScreenMat->SetTextureParameterValue(TEXT("Tex"), ScreenTex);
	}
	TArray<FColor>* Buf = new TArray<FColor>();
	Buf->Init(FColor::Black, W * H);
	const float DotR = Px * FillR / 2, CapR = W / 2.f;
	const uint8 OffB = (uint8)FMath::RoundToInt(255 * Off);
	for (int32 R = 0; R < Rows; R++)
	{
		const float Y = (R + 0.5f) * Px + (H - Rows * Px) / 2.f;
		for (int32 K = 0; K < Cols; K++)
		{
			const float X = (K + 0.5f) * Px;
			const float Cy = FMath::Clamp(Y, CapR, H - CapR);
			if (FMath::Sqrt(FMath::Square(X - CapR) + FMath::Square(Y - Cy)) > CapR - Px * 0.5f) continue;
			const uint8 V = Lit[R * Cols + K] ? 255 : OffB;
			for (int32 Py = FMath::FloorToInt(Y - DotR); Py <= FMath::CeilToInt(Y + DotR); Py++)
				for (int32 Pxx = FMath::FloorToInt(X - DotR); Pxx <= FMath::CeilToInt(X + DotR); Pxx++)
					if (Py >= 0 && Py < H && Pxx >= 0 && Pxx < W && FMath::Square(Pxx + 0.5f - X) + FMath::Square(Py + 0.5f - Y) <= DotR * DotR)
						(*Buf)[Py * W + Pxx] = FColor(V, V, V, 255);
		}
	}
	FUpdateTextureRegion2D* Region = new FUpdateTextureRegion2D(0, 0, 0, 0, W, H);
	ScreenTex->UpdateTextureRegions(0, 1, Region, W * 4, 4, (uint8*)Buf->GetData(),
		[Buf](uint8*, const FUpdateTextureRegion2D* Rg) { delete Buf; delete Rg; });
}

void ALSDriver::OnScreenshot(int32 W, int32 H, const TArray<FColor>& Pixels)
{
	if (BurstLeft > 0)
	{
		const FString Path = FPaths::ProjectSavedDir() / TEXT("Bursts") / FString::Printf(TEXT("burst_%d_%02d.png"), BurstId, BurstIndex++);
		BurstLeft--;
		TArray<FColor> Copy = Pixels;
		AsyncTask(ENamedThreads::AnyBackgroundThreadNormalTask, [Copy = MoveTemp(Copy), W, H, Path]() mutable {
			for (FColor& C : Copy) C.A = 255;
			TArray64<uint8> Png;
			FImageUtils::PNGCompressImageArray(W, H, TArrayView64<const FColor>(Copy.GetData(), Copy.Num()), Png);
			FFileHelper::SaveArrayToFile(TArrayView64<const uint8>(Png.GetData(), Png.Num()), *Path);
		});
		if (BurstLeft == 0) UE_LOG(LogTemp, Log, TEXT("LS burst %d saved (%d frames) in %s"), BurstId, BurstFrames, *FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Bursts")));
		return;
	}
	if (PendingCapture.IsEmpty() || !Socket || !Socket->IsConnected()) return;
	TArray<FColor> Opaque = Pixels;
	for (FColor& C : Opaque) C.A = 255;
	TArray64<uint8> Png;
	FImageUtils::PNGCompressImageArray(W, H, TArrayView64<const FColor>(Opaque.GetData(), Opaque.Num()), Png);
	const FString Msg = FString::Printf(TEXT("{\"cmd\":\"frame_png\",\"req\":%d,\"name\":\"%s\",\"png\":\"%s\"}"),
		NextReq++, *PendingCapture, *FBase64::Encode(Png.GetData(), Png.Num()));
	Socket->Send(Msg);
	UE_LOG(LogTemp, Log, TEXT("LS frame %s sent (%dx%d)"), *PendingCapture, W, H);
	PendingCapture.Empty();
}

void ALSDriver::SetCVar(const TCHAR* Name, float Value)
{
	const float* Was = Applied.Find(Name);
	if (Was && *Was == Value) return;
	if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(Name))
	{
		V->Set(*FString::SanitizeFloat(Value), ECVF_SetByConsole);
		UE_LOG(LogTemp, Log, TEXT("LS render %s = %g"), Name, Value);
	}
	else UE_LOG(LogTemp, Warning, TEXT("LS render: no console variable %s"), Name);
	Applied.Add(Name, Value);
}

void ALSDriver::ApplyRender(bool bIdle)
{
	if (!Params.Contains(TEXT("render.max_fps"))) return;   // not connected yet
	// Registry lever -> console variable (registry/params.toml, group "render").
	static const TPair<const TCHAR*, const TCHAR*> Levers[] = {
		{TEXT("render.tsr_history"), TEXT("r.TSR.History.ScreenPercentage")},
		{TEXT("render.reflection_max_roughness"), TEXT("r.Lumen.Reflections.MaxRoughnessToTrace")},
		{TEXT("render.reflection_hit_lighting"), TEXT("r.Lumen.HardwareRayTracing.LightingMode")},
		{TEXT("render.gi_downsample"), TEXT("r.Lumen.ScreenProbeGather.DownsampleFactor")},
		{TEXT("render.shadow_samples"), TEXT("r.MegaLights.NumSamplesPerPixel")},
		{TEXT("render.bloom_quality"), TEXT("r.BloomQuality")},
		{TEXT("render.motion_blur_quality"), TEXT("r.MotionBlurQuality")},
		{TEXT("render.fsr"), TEXT("r.FidelityFX.FSR.Enabled")},           // overrides screen percentage
		{TEXT("render.fsr_mode"), TEXT("r.FidelityFX.FSR.QualityMode")},
		{TEXT("render.frame_generation"), TEXT("r.FidelityFX.FI.Enabled")},
		{TEXT("render.record_reactive"), TEXT("r.FidelityFX.FSR.ReactiveMaskCustomStencilScale")},
		{TEXT("render.record_reactive"), TEXT("r.FidelityFX.FSR.ReactiveHistoryCustomStencilScale")},
	};
	SetCVar(TEXT("t.MaxFPS"), bIdle ? Num(TEXT("render.idle_fps"), 20) : Num(TEXT("render.max_fps"), 60));
	// Internal resolution: FSR's mode sets it when FSR is on (its scale
	// factors), otherwise render.screen_percentage.
	static const float FsrScale[] = {1.f, 1.5f, 1.7f, 2.f, 3.f};
	const bool bFsr = Num(TEXT("render.fsr"), 0) > 0.5f;
	SetCVar(TEXT("r.ScreenPercentage"), bFsr ? 100.f / FsrScale[FMath::Clamp((int32)Num(TEXT("render.fsr_mode"), 3), 0, 4)] : Num(TEXT("render.screen_percentage"), 50));
	for (const auto& L : Levers)
		if (const float* V = Params.Find(L.Key)) SetCVar(L.Value, *V);

	// Record groove detail: raw groove walls (fade 0, averaged by the upscaler:
	// trails and moire) or drawn at a pitch resolved on the pixel
	// grid at no less than groove_min_px pixels per groove (fade 1).
	static const TPair<const TCHAR*, const TCHAR*> Grooves[] = {
		{TEXT("render.groove_fade"), TEXT("GrooveFade")}, {TEXT("instrument.groove_min_px"), TEXT("GrooveMinPixels")}, {TEXT("instrument.groove_spread"), TEXT("GrooveSpread")},
		{TEXT("instrument.groove_resolve_px"), TEXT("GrooveResolvePixels")},
		{TEXT("instrument.groove_life"), TEXT("GrooveLife")}, {TEXT("instrument.groove_life_freq"), TEXT("GrooveLifeFreq")}};
	for (const auto& G : Grooves)
	{
		const float V = Num(G.Key, -1.f);
		if (V < 0.f || (Applied.Contains(G.Value) && Applied[G.Value] == V)) continue;
		for (UMaterialInstanceDynamic* M : RecordMats) M->SetScalarParameterValue(G.Value, V);
		Applied.Add(G.Value, V);
	}

	// The key light's shadow path: MegaLights (sampled, suits many small
	// lights) or the standard path, ray traced or shadow-mapped.
	const int32 KeyShadow = (int32)Num(TEXT("render.key_shadow"), 0);
	if (KeyShadow != AppliedKeyShadow)
	{
		TArray<AActor*> Shadowed;
		for (AActor* A : KeyLights) Shadowed.Add(A);
		Shadowed.Add(FillLight);
		for (AActor* A : Shadowed)
			if (ULightComponent* K = LightOf(A))
			{
				K->bAllowMegaLights = KeyShadow <= 1;
				K->MegaLightsShadowMethod = KeyShadow == 1 ? EMegaLightsShadowMethod::VirtualShadowMap : EMegaLightsShadowMethod::Default;
				K->CastRaytracedShadow = KeyShadow == 2 ? ECastRayTracedShadow::Enabled : KeyShadow == 3 ? ECastRayTracedShadow::Disabled : ECastRayTracedShadow::UseProjectSetting;
				K->MarkRenderStateDirty();
			}
		AppliedKeyShadow = KeyShadow;
		UE_LOG(LogTemp, Log, TEXT("LS render key shadow = %d"), KeyShadow);
	}
}

void ALSDriver::ToggleFullscreen()
{
	UGameUserSettings* S = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	if (!S) return;
	const bool bFull = S->GetFullscreenMode() != EWindowMode::Windowed;
	if (!bFull) S->SetScreenResolution(NativeResolution(S));
	S->SetFullscreenMode(bFull ? EWindowMode::Windowed : EWindowMode::Fullscreen);
	S->ApplySettings(false);
}

void ALSDriver::LeaveFullscreen()
{
	UGameUserSettings* S = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	if (!S || S->GetFullscreenMode() == EWindowMode::Windowed) return;
	S->SetFullscreenMode(EWindowMode::Windowed);
	S->ApplySettings(false);
}

void ALSDriver::SendCmd(const FString& Json)
{
	if (Socket && Socket->IsConnected()) Socket->Send(Json);
}

void ALSDriver::ToggleLight()
{
	SendCmd(FString::Printf(TEXT("{\"cmd\":\"set\",\"req\":%d,\"id\":\"light.state\",\"value\":\"%s\"}"), NextReq++, LightState == TEXT("lit") ? TEXT("night") : TEXT("lit")));
}

void ALSDriver::SaveFrame()
{
	SendCmd(FString::Printf(TEXT("{\"cmd\":\"screenshot\",\"req\":%d,\"source\":\"face\"}"), NextReq++));
}

void ALSDriver::ReportStats(float Dt)
{
	const float Cap = Num(TEXT("render.max_fps"), 60);
	FrameMs.Add(Dt * 1000.f);
	GpuMs.Add(FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0)));
	StatFrames++;
	if (Dt * 1000.f > 1.5f * 1000.f / Cap) StatDropped++;
	if ((StatsClock += Dt) < 1.f || FrameMs.Num() < 2) return;
	FrameMs.Sort();
	GpuMs.Sort();
	const float P50 = FrameMs[FrameMs.Num() / 2], P999 = FrameMs[FMath::Min(FrameMs.Num() - 1, (int32)(FrameMs.Num() * 0.999f))];
	FIntPoint Size(0, 0);
	if (GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport) Size = GEngine->GameViewport->Viewport->GetSizeXY();
	const bool bFsr = Num(TEXT("render.fsr"), 0) > 0.5f;
	SendCmd(FString::Printf(TEXT("{\"cmd\":\"stats\",\"req\":%d,\"fps\":%.2f,\"p50\":%.3f,\"p999\":%.3f,\"frames\":%lld,\"dropped\":%lld,\"renderer\":\"unreal\",\"output\":\"%s %d%%\",\"width\":%d,\"height\":%d,\"gpu_p50\":%.3f,\"gpu_max\":%.3f}"),
		NextReq++, 1000.f / P50, P50, P999, StatFrames, StatDropped, bFsr ? TEXT("FSR 4") : TEXT("TSR"),
		FMath::RoundToInt(Applied.FindRef(TEXT("r.ScreenPercentage"))), Size.X, Size.Y, GpuMs[GpuMs.Num() / 2], GpuMs.Last()));
	FrameMs.Reset();
	GpuMs.Reset();
	StatsClock = 0;
}

// The TV camera's distance (instrument.camera_distance_cm), framing kept: the
// field of view follows so the plinth fills the same share of the screen.
// Far is flatter; near gives frame-history systems usable depth differences.
void ALSDriver::ApplyCamera()
{
	ACameraActor* Cam = Cast<ACameraActor>(Camera);
	const float D = Num(TEXT("instrument.camera_distance_cm"), 1000.f);
	if (!Cam || D == AppliedCameraDistance) return;
	AppliedCameraDistance = D;
	const FVector L = Cam->GetActorLocation();
	Cam->SetActorLocation(FVector(L.X, L.Y, D));
	Cam->GetCameraComponent()->SetFieldOfView(FMath::RadiansToDegrees(2.f * FMath::Atan(FramingHalfWidthCm / D)));
	UE_LOG(LogTemp, Log, TEXT("LS camera %.0f cm, fov %.2f"), D, Cam->GetCameraComponent()->FieldOfView);
}
