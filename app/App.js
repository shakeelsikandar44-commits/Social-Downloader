import { useState } from 'react';
import { ActivityIndicator, Alert, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { Picker } from '@react-native-picker/picker';
import * as FileSystem from 'expo-file-system/legacy';
import * as MediaLibrary from 'expo-media-library/legacy';

// .env file se aata hai (dekhein .env.example)
const SERVER = process.env.EXPO_PUBLIC_SERVER_URL || 'http://192.168.1.10:8000';
const API_KEY = process.env.EXPO_PUBLIC_API_KEY || '';
const PLATFORMS = { youtube: 'YouTube', tiktok: 'TikTok', instagram: 'Instagram', facebook: 'Facebook' };

export default function App() {
  const [platform, setPlatform] = useState('youtube');
  const [url, setUrl] = useState('');
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState('');

  async function download(quality) {
    if (!url.trim()) return Alert.alert('Link paste karein');
    setBusy(true);
    setStatus('Video tayyar ho rahi hai...');
    const file = `${FileSystem.cacheDirectory}video-${Date.now()}.mp4`;
    try {
      const perm = await MediaLibrary.requestPermissionsAsync(true);
      if (!perm.granted) throw new Error('Gallery ki ijazat zaroori hai.');
      const query = `platform=${platform}&quality=${quality}&url=${encodeURIComponent(url.trim())}`;
      const task = FileSystem.createDownloadResumable(`${SERVER}/download?${query}`, file, { headers: { 'X-API-Key': API_KEY } }, (p) => {
        if (p.totalBytesExpectedToWrite > 0) {
          setStatus(`Download: ${Math.round((p.totalBytesWritten / p.totalBytesExpectedToWrite) * 100)}%`);
        }
      });
      const result = await task.downloadAsync();
      if (result.status !== 200) {
        const body = await FileSystem.readAsStringAsync(file);
        let message = 'Download nahi ho saka.';
        try { message = JSON.parse(body).detail; } catch {}
        throw new Error(message);
      }
      await MediaLibrary.saveToLibraryAsync(file);
      setStatus('✅ Video gallery mein save ho gayi');
    } catch (e) {
      setStatus(`❌ ${e.message}`);
    } finally {
      await FileSystem.deleteAsync(file, { idempotent: true });
      setBusy(false);
    }
  }

  return (
    <ScrollView style={s.screen} contentContainerStyle={s.content} keyboardShouldPersistTaps="handled">
      <Text style={s.title}>Social Downloader</Text>
      <Text style={s.label}>Platform</Text>
      <View style={s.box}>
        <Picker selectedValue={platform} onValueChange={setPlatform} enabled={!busy} style={s.picker} dropdownIconColor="#fff" itemStyle={s.picker}>
          {Object.entries(PLATFORMS).map(([value, label]) => <Picker.Item key={value} value={value} label={label} />)}
        </Picker>
      </View>
      <Text style={s.label}>Video link</Text>
      <TextInput style={[s.box, s.input]} value={url} onChangeText={setUrl} editable={!busy}
        placeholder={`${PLATFORMS[platform]} ka link paste karein`} placeholderTextColor="#777" autoCapitalize="none" autoCorrect={false} />
      {[['hd', 'Download in HD Quality'], ['normal', 'Download in Normal Quality']].map(([q, label]) => (
        <Pressable key={q} style={[s.button, q === 'normal' && s.secondary, busy && s.off]} disabled={busy} onPress={() => download(q)}>
          <Text style={s.buttonText}>{label}</Text>
        </Pressable>
      ))}
      {busy && <ActivityIndicator color="#fff" />}
      <Text style={s.status}>{status}</Text>
    </ScrollView>
  );
}

const s = StyleSheet.create({
  screen: { flex: 1, backgroundColor: '#101014' },
  content: { padding: 24, paddingTop: 72, gap: 12 },
  title: { color: '#fff', fontSize: 32, fontWeight: '700', marginBottom: 12 },
  label: { color: '#aaa' },
  box: { backgroundColor: '#1d1d24', borderRadius: 12 },
  picker: { color: '#fff' },
  input: { color: '#fff', padding: 16 },
  button: { backgroundColor: '#e5383b', borderRadius: 12, padding: 16, alignItems: 'center' },
  secondary: { backgroundColor: '#3a3a46' },
  off: { opacity: 0.5 },
  buttonText: { color: '#fff', fontWeight: '600', fontSize: 16 },
  status: { color: '#ddd', textAlign: 'center' },
});
