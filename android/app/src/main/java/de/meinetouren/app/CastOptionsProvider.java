package de.meinetouren.app;

import android.content.Context;

import com.google.android.gms.cast.CastMediaControlIntent;
import com.google.android.gms.cast.framework.CastOptions;
import com.google.android.gms.cast.framework.OptionsProvider;
import com.google.android.gms.cast.framework.SessionProvider;

import java.util.List;

/**
 * 3.81.0 Einstellungen für Google Cast (über AndroidManifest „OPTIONS_PROVIDER_CLASS_NAME“ eingebunden).
 * Standard-Medienempfänger von Google: zeigt Bilder und Videos von einer Adresse, braucht keine Registrierung bei Google.
 * Sitzungen werden nicht über einen App-Neustart hinweg wiederaufgenommen und beim Beenden schließt der Empfänger (der Fernseher kehrt zum Startbild zurück).
 */
public class CastOptionsProvider implements OptionsProvider {
    @Override
    public CastOptions getCastOptions(Context context) {
        return new CastOptions.Builder()
                .setReceiverApplicationId(CastMediaControlIntent.DEFAULT_MEDIA_RECEIVER_APPLICATION_ID)
                .setStopReceiverApplicationWhenEndingSession(true)
                .setResumeSavedSession(false)
                .setEnableReconnectionService(false)
                .build();
    }

    @Override
    public List<SessionProvider> getAdditionalSessionProviders(Context context) {
        return null;
    }
}
