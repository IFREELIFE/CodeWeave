package example.stockdesk

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.listSaver
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { MaterialTheme { DispatchScreen() } }
    }
}

private val inventorySaver = listSaver<Inventory, Any>(
    save = { listOf(it.left, it.input, it.message) },
    restore = { Inventory(it[0] as Int, it[1] as String, it[2] as String) }
)

@Composable
private fun DispatchScreen() {
    var state by rememberSaveable(stateSaver = inventorySaver) { mutableStateOf(Inventory()) }
    Scaffold { insets ->
        Column(
            modifier = Modifier.fillMaxSize().padding(insets).imePadding()
                .verticalScroll(rememberScrollState()).padding(24.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            Text("出库台", style = MaterialTheme.typography.headlineLarge)
            FilledTonalButton(onClick = { state = Inventory() }) { Text("重置演示数据") }
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(20.dp)) {
                    Text("A01    可用库存", style = MaterialTheme.typography.labelLarge)
                    Text("${state.left} 件", style = MaterialTheme.typography.displayMedium)
                }
            }
            OutlinedTextField(
                value = state.input,
                onValueChange = { if (it.length <= 16) state = state.edit(it) },
                label = { Text("出库数量") },
                singleLine = true,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                modifier = Modifier.fillMaxWidth()
            )
            Button(
                onClick = { state = state.dispatch() },
                enabled = state.input.isNotEmpty(),
                modifier = Modifier.fillMaxWidth()
            ) { Text("确认出库") }
            if (state.message.isNotEmpty()) Text(state.message)
        }
    }
}
