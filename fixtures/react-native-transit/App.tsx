import React from 'react';
import { SafeAreaView, StyleSheet, Text, View } from 'react-native';
import { theme } from './src/theme';

export default function App() {
  return (
    <SafeAreaView style={styles.screen}>
      <Text style={styles.title}>NORTH / LINE</Text>
      <Text style={styles.subtitle}>LIVE DEPARTURES</Text>
      <View style={styles.row}>
        <Text style={styles.route}>N4</Text>
        <Text style={styles.destination}>Central Station</Text>
        <Text style={styles.time}>3 min</Text>
      </View>
    </SafeAreaView>
  );
}
const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: theme.background, padding: 20, justifyContent: 'center' },
  title: { color: theme.ink, fontSize: 30, fontWeight: '800', letterSpacing: 1 },
  subtitle: { color: theme.signal, fontSize: 12, fontWeight: '700', marginVertical: 20 },
  row: { backgroundColor: theme.panel, borderRadius: theme.radius, padding: 16, flexDirection: 'row', alignItems: 'center' },
  route: { color: theme.signal, fontSize: 20, fontWeight: '800' },
  destination: { color: theme.ink, fontSize: 16, flex: 1, marginHorizontal: 16 },
  time: { color: theme.signal, fontSize: 16, fontWeight: '700' },
});
