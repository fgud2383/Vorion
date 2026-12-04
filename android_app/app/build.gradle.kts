import java.io.File

plugins {
    id("com.android.application")
}

android {
    namespace = "com.vorionrobotics.vorion"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.vorionrobotics.vorion"
        minSdk = 24
        targetSdk = 35
        versionCode = 21
        versionName = "4.1-demo"
    }

    val ksPath = System.getenv("VORION_KEYSTORE_PATH") ?: ""
    val ksPassword = System.getenv("KEYSTORE_PASSWORD") ?: ""
    val kAlias = System.getenv("KEY_ALIAS") ?: ""
    val kPassword = System.getenv("KEY_PASSWORD") ?: ""
    val hasReleaseKeystore = ksPath.isNotEmpty() && File(ksPath).exists() && ksPassword.isNotEmpty() && kAlias.isNotEmpty()

    signingConfigs {
        if (hasReleaseKeystore) {
            create("release") {
                storeFile = File(ksPath)
                storePassword = ksPassword
                keyAlias = kAlias
                keyPassword = if (kPassword.isNotEmpty()) kPassword else ksPassword
                enableV1Signing = true
                enableV2Signing = true
                enableV3Signing = true
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = if (hasReleaseKeystore) {
                signingConfigs.getByName("release")
            } else {
                signingConfigs.getByName("debug")
            }
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    implementation(platform("org.jetbrains.kotlin:kotlin-bom:1.8.22"))
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("androidx.webkit:webkit:1.11.0")
}
