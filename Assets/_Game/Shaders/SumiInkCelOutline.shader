Shader "MISCAST/URP/SumiInkCelOutline"
{
    Properties
    {
        // Optional hand-painted gouache albedo texture
        [MainTexture] _BaseMap ("Albedo Map", 2D) = "white" {}

        // Flat material base color (25% grounded value role)
        [MainColor] _BaseColor ("Base Color", Color) = (0.5, 0.16, 0.18, 1)

        // Cool cavern gouache shadow multiplier (70% shadow integration)
        _ShadowTint ("Chiaroscuro Shadow Tint", Color) = (0.34, 0.32, 0.42, 1)

        // Cel-band threshold along N dot L
        _ShadowThreshold ("Shadow Threshold", Range(-0.3, 0.5)) = 0.06

        // Softness of gouache brush transition edge
        _ShadowSoftness ("Shadow Edge Softness", Range(0.005, 0.25)) = 0.045

        // 5% focal rim accent (foxfire ember or cyan Koi mist)
        [HDR] _RimColor ("Stance Rim Accent", Color) = (0.0, 0.0, 0.0, 0.0)

        // Sharpness of directional rim highlight
        _RimPower ("Rim Power", Range(1.0, 8.0)) = 3.6

        // Inner ink crease darkening near grazing silhouettes
        _InnerInkStrength ("Inner Ink Crease", Range(0.0, 1.0)) = 0.28

        // Sumi-ink outline color (never pure #000000)
        _OutlineColor ("Sumi Ink Outline Color", Color) = (0.055, 0.058, 0.072, 1)

        // Base world-space thickness of tapered sumi-ink outline
        _OutlineWidth ("Outline Width (Meters)", Range(0.0, 0.03)) = 0.0075
    }

    SubShader
    {
        Tags
        {
            "RenderPipeline" = "UniversalPipeline"
            "RenderType" = "Opaque"
            "Queue" = "Geometry"
        }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
            float4 _BaseMap_ST;
            half4 _BaseColor;
            half4 _ShadowTint;
            half _ShadowThreshold;
            half _ShadowSoftness;
            half4 _RimColor;
            half _RimPower;
            half _InnerInkStrength;
            half4 _OutlineColor;
            float _OutlineWidth;
        CBUFFER_END
        ENDHLSL

        // Pass 0: Gouache 2-Band Chiaroscuro Cel Shading + Stance Rim Accent
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Cull Back
            ZWrite On
            ZTest LEqual

            HLSLPROGRAM
            #pragma vertex VertLit
            #pragma fragment FragLit
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_BaseMap);
            SAMPLER(sampler_BaseMap);

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS   : NORMAL;
                half4 color       : COLOR; // painted shading from Blender; white when the mesh has none
                float2 uv         : TEXCOORD0;
            };

            struct Varyings
            {
                float4 positionHCS : SV_POSITION;
                float2 uv          : TEXCOORD0;
                float3 normalWS    : TEXCOORD1;
                float3 positionWS  : TEXCOORD2;
                half3 paint        : TEXCOORD3;
            };

            Varyings VertLit(Attributes IN)
            {
                Varyings OUT;
                VertexPositionInputs posInputs = GetVertexPositionInputs(IN.positionOS.xyz);
                OUT.positionHCS = posInputs.positionCS;
                OUT.positionWS  = posInputs.positionWS;
                OUT.normalWS    = TransformObjectToWorldNormal(IN.normalOS);
                OUT.uv          = TRANSFORM_TEX(IN.uv, _BaseMap);
                OUT.paint       = IN.color.rgb;
                return OUT;
            }

            half4 FragLit(Varyings IN) : SV_Target
            {
                half4 texCol = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, IN.uv) * _BaseColor;
                texCol.rgb *= IN.paint;
                float3 N = normalize(IN.normalWS);
                float3 V = GetWorldSpaceNormalizeViewDir(IN.positionWS);

                float4 shadowCoord = TransformWorldToShadowCoord(IN.positionWS);
                Light mainLight = GetMainLight(shadowCoord);
                half ndotl = dot(N, mainLight.direction);
                half litTerm = ndotl * mainLight.shadowAttenuation;

                half celBand = smoothstep(_ShadowThreshold - _ShadowSoftness, _ShadowThreshold + _ShadowSoftness, litTerm);
                half3 shaded = lerp(texCol.rgb * _ShadowTint.rgb, texCol.rgb * mainLight.color, celBand);

                // Warm camp lantern & additional point lights (stepped gouache falloff)
                #ifdef _ADDITIONAL_LIGHTS
                uint lightCount = GetAdditionalLightsCount();
                for (uint li = 0u; li < lightCount; ++li)
                {
                    Light addLight = GetAdditionalLight(li, IN.positionWS);
                    half addNdotL = saturate(dot(N, addLight.direction));
                    half addBand = smoothstep(0.05h, 0.35h, addNdotL * addLight.distanceAttenuation);
                    shaded += texCol.rgb * addLight.color * (addBand * 0.55h);
                }
                #endif

                // Subtle sumi-ink grazing crease
                half ndotv = saturate(dot(N, V));
                half inkCrease = lerp(1.0h - _InnerInkStrength, 1.0h, smoothstep(0.08h, 0.42h, ndotv));
                shaded *= inkCrease;

                // 5% directional stance/boon rim highlight
                half fresnel = pow(1.0h - ndotv, _RimPower);
                half rimMask = fresnel * saturate(ndotl + 0.35h);
                shaded += _RimColor.rgb * (rimMask * _RimColor.a);

                return half4(shaded, 1.0h);
            }
            ENDHLSL
        }

        // Pass 1: Inverted-Hull Tapered Sumi-Ink Outline (rendered automatically by URP SRPDefaultUnlit)
        Pass
        {
            Name "SumiInkOutline"
            Tags { "LightMode" = "SRPDefaultUnlit" }
            Cull Front
            ZWrite On
            ZTest LEqual

            HLSLPROGRAM
            #pragma vertex VertOutline
            #pragma fragment FragOutline

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS   : NORMAL;
            };

            struct Varyings
            {
                float4 positionHCS : SV_POSITION;
            };

            Varyings VertOutline(Attributes IN)
            {
                Varyings OUT;
                float3 normWS = TransformObjectToWorldNormal(IN.normalOS);
                float3 posWS  = TransformObjectToWorld(IN.positionOS.xyz);

                // Organic calligraphic line-weight modulation (thicker under overhangs, tapered on tops)
                float taper = lerp(1.22, 0.72, saturate(normWS.y * 0.5 + 0.5));
                posWS += normWS * (_OutlineWidth * taper);

                OUT.positionHCS = TransformWorldToHClip(posWS);
                return OUT;
            }

            half4 FragOutline(Varyings IN) : SV_Target
            {
                return half4(_OutlineColor.rgb, 1.0h);
            }
            ENDHLSL
        }

        // Pass 2: URP ShadowCaster
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }
            ZWrite On
            ZTest LEqual
            ColorMask 0
            Cull Back

            HLSLPROGRAM
            #pragma vertex ShadowPassVertex
            #pragma fragment ShadowPassFragment
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"

            float3 _LightDirection;

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS   : NORMAL;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
            };

            Varyings ShadowPassVertex(Attributes input)
            {
                Varyings output;
                float3 positionWS = TransformObjectToWorld(input.positionOS.xyz);
                float3 normalWS = TransformObjectToWorldNormal(input.normalOS);
                output.positionCS = TransformWorldToHClip(ApplyShadowBias(positionWS, normalWS, _LightDirection));
                #if UNITY_REVERSED_Z
                output.positionCS.z = min(output.positionCS.z, output.positionCS.w * UNITY_NEAR_CLIP_VALUE);
                #else
                output.positionCS.z = max(output.positionCS.z, output.positionCS.w * UNITY_NEAR_CLIP_VALUE);
                #endif
                return output;
            }

            half4 ShadowPassFragment(Varyings input) : SV_Target
            {
                return 0;
            }
            ENDHLSL
        }

        // Pass 3: URP DepthOnly
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            ZWrite On
            ColorMask 0
            Cull Back

            HLSLPROGRAM
            #pragma vertex DepthVert
            #pragma fragment DepthFrag

            struct Attributes { float4 positionOS : POSITION; };
            struct Varyings   { float4 positionCS : SV_POSITION; };

            Varyings DepthVert(Attributes IN)
            {
                Varyings OUT;
                OUT.positionCS = TransformObjectToHClip(IN.positionOS.xyz);
                return OUT;
            }

            half4 DepthFrag(Varyings IN) : SV_Target
            {
                return 0;
            }
            ENDHLSL
        }
    }
}
