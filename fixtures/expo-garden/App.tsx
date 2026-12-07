import React from 'react';
import { SafeAreaView, StyleSheet, Text, View } from 'react-native';
import { theme } from './src/theme';

export default function App() {
  return (
    <SafeAreaView style={styles.screen}>
      <Text style={styles.eyebrow}>KHU VƯỜN CỦA BẠN</Text>
      <Text style={styles.title}>Vườn Nhỏ</Text>
      <View style={styles.card}>
        <Text style={styles.cardTitle}>Hôm nay gieo một điều nhỏ</Text>
        <Text style={styles.body}>Chăm cây, giữ nhịp sống chậm mỗi ngày.</Text>
      </View>
    </SafeAreaView>
  );
}
const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: theme.background, padding: 24, justifyContent: 'center' },
  eyebrow: { color: theme.accent, fontSize: 12, fontWeight: '700', letterSpacing: 2 },
  title: { color: theme.ink, fontSize: 40, fontWeight: '700', marginVertical: 20 },
  card: { backgroundColor: theme.card, borderRadius: theme.radius, padding: 24 },
  cardTitle: { color: theme.ink, fontSize: 22, fontWeight: '600' },
  body: { color: theme.ink, fontSize: 16, lineHeight: 24, marginTop: 12 },
});
