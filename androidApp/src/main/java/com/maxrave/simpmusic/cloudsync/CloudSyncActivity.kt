package com.maxrave.simpmusic.cloudsync

import android.content.Intent
import android.os.Bundle
import androidx.activity.compose.setContent
import androidx.appcompat.app.AppCompatActivity
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.launch
import org.koin.android.ext.android.inject

class CloudSyncActivity : AppCompatActivity() {
    private val cloudSyncAuth: CloudSyncAuth by inject()
    private val cloudSyncPlaybackSync: CloudSyncPlaybackSync by inject()
    private val emailState = mutableStateOf<String?>(null)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        handleAuthIntent(intent)
        emailState.value = cloudSyncAuth.authenticatedEmail()
        setContent {
            MaterialTheme {
                CloudSyncPage(
                    isConfigured = cloudSyncAuth.isConfigured,
                    emailState = emailState,
                    onBack = { finish() },
                    onSignIn = {
                        cloudSyncAuth.signInWithGoogle()
                    },
                    onSignOut = {
                        cloudSyncAuth.signOut()
                        emailState.value = cloudSyncAuth.authenticatedEmail()
                    },
                    onSync = { cloudSyncPlaybackSync.syncNow() },
                )
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleAuthIntent(intent)
        emailState.value = cloudSyncAuth.authenticatedEmail()
    }

    override fun onResume() {
        super.onResume()
        emailState.value = cloudSyncAuth.authenticatedEmail()
    }

    private fun handleAuthIntent(intent: Intent?) {
        if (intent?.data?.let {
                it.scheme == "simpmusic" && it.host == "auth-callback"
            } == true
        ) {
            cloudSyncAuth.handleCallback(intent)
        }
    }
}

@Composable
private fun CloudSyncPage(
    isConfigured: Boolean,
    emailState: androidx.compose.runtime.MutableState<String?>,
    onBack: () -> Unit,
    onSignIn: suspend () -> Unit,
    onSignOut: suspend () -> Unit,
    onSync: suspend () -> CloudSyncResult,
) {
    val scope = rememberCoroutineScope()
    var busy by androidx.compose.runtime.remember { mutableStateOf(false) }
    var error by androidx.compose.runtime.remember { mutableStateOf<String?>(null) }
    var syncStatus by androidx.compose.runtime.remember {
        mutableStateOf("Listening history has not been synced yet.")
    }

    Surface(modifier = Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
        Column(
            modifier = Modifier.fillMaxSize().padding(24.dp),
            verticalArrangement = Arrangement.spacedBy(18.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                OutlinedButton(onClick = onBack) { Text("Back") }
                Spacer(Modifier.width(12.dp))
                Text("SimpCloud Sync", style = MaterialTheme.typography.headlineSmall)
            }

            Text(
                "Use your Google account to connect SimpMusic to your private cloud space.",
                style = MaterialTheme.typography.bodyLarge,
            )

            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(20.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainer),
            ) {
                Column(
                    modifier = Modifier.fillMaxWidth().padding(20.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    Text(
                        if (emailState.value.isNullOrBlank()) "Not connected" else "Google account connected",
                        style = MaterialTheme.typography.titleMedium,
                    )
                    if (!emailState.value.isNullOrBlank()) {
                        Text(emailState.value.orEmpty(), style = MaterialTheme.typography.bodyMedium)
                    } else {
                        Text(
                            "Sign in to establish your SimpCloud identity.",
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                    }

                    if (!isConfigured) {
                        Text(
                            "Cloud Sync is not configured. Check the Supabase build configuration.",
                            color = MaterialTheme.colorScheme.error,
                        )
                    } else if (emailState.value.isNullOrBlank()) {
                        Button(
                            onClick = {
                                error = null
                                scope.launch {
                                    busy = true
                                    try {
                                        onSignIn()
                                    } catch (t: Throwable) {
                                        error = t.message ?: "Google sign-in could not be started."
                                    } finally {
                                        busy = false
                                    }
                                }
                            },
                            enabled = !busy,
                            modifier = Modifier.fillMaxWidth(),
                        ) {
                            if (busy) {
                                CircularProgressIndicator()
                            } else {
                                Text("Continue with Google")
                            }
                        }
                    } else {
                        Button(
                            onClick = {
                                error = null
                                scope.launch {
                                    busy = true
                                    try {
                                        val result = onSync()
                                        syncStatus = "Sync complete. Uploaded ${result.uploaded} plays and downloaded ${result.downloaded} plays."
                                    } catch (t: Throwable) {
                                        error = t.message ?: "Cloud sync failed."
                                    } finally {
                                        busy = false
                                    }
                                }
                            },
                            enabled = !busy,
                            modifier = Modifier.fillMaxWidth(),
                        ) {
                            Text("Sync listening history")
                        }
                        Text(syncStatus, style = MaterialTheme.typography.bodySmall)
                        OutlinedButton(
                            onClick = {
                                error = null
                                scope.launch {
                                    busy = true
                                    try {
                                        onSignOut()
                                    } catch (t: Throwable) {
                                        error = t.message ?: "Could not sign out."
                                    } finally {
                                        emailState.value = null
                                        busy = false
                                    }
                                }
                            },
                            enabled = !busy,
                            modifier = Modifier.fillMaxWidth(),
                        ) {
                            Text("Sign out")
                        }
                    }
                    if (error != null) {
                        Text(error.orEmpty(), color = MaterialTheme.colorScheme.error)
                    }
                    if (busy) {
                        Spacer(Modifier.height(2.dp))
                        CircularProgressIndicator()
                    }
                }
            }

            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(20.dp),
            ) {
                Column(
                    modifier = Modifier.padding(20.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    Text("What happens next", style = MaterialTheme.typography.titleMedium)
                    Text(
                        "Your SimpCloud identity is based only on the Google account connected here. Your YouTube Music sign-in is independent. This stage synchronizes new listening history between devices. Insights, audio effects and app settings will follow in later stages.",
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                    Text(
                        "Your YouTube cookies and passwords are never uploaded.",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
            }
        }
    }
}
