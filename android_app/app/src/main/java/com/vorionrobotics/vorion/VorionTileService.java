package com.vorionrobotics.vorion;

import android.content.Intent;
import android.os.Build;
import android.service.quicksettings.Tile;
import android.service.quicksettings.TileService;

import androidx.annotation.RequiresApi;

/** Android Bildirim Paneli (Quick Settings) tek dokunuşla V.O.R.I.O.N başlatıcı */
@RequiresApi(api = Build.VERSION_CODES.N)
public class VorionTileService extends TileService {
    @Override
    public void onStartListening() {
        super.onStartListening();
        Tile tile = getQsTile();
        if (tile != null) {
            tile.setLabel("V.O.R.I.O.N");
            tile.setState(Tile.STATE_ACTIVE);
            tile.updateTile();
        }
    }

    @Override
    public void onClick() {
        super.onClick();
        Intent intent = new Intent(this, MainActivity.class);
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        intent.putExtra("vorion_quick_listen", true);
        startActivityAndCollapse(intent);
    }
}
