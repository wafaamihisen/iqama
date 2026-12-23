import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'api.dart';
import 'screens/guest_home.dart';
import 'screens/login.dart';
import 'screens/worker_home.dart';

const cedar = Color(0xFF2E5E4E);
const brass = Color(0xFFA8823A);
const stone = Color(0xFFF4F6F3);

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Api.load();
  runApp(const IqamaApp());
}

class IqamaApp extends StatelessWidget {
  const IqamaApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'إقامة',
      debugShowCheckedModeBanner: false,
      locale: const Locale('ar'),
      supportedLocales: const [Locale('ar'), Locale('en')],
      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: cedar, primary: cedar, secondary: brass, surface: Colors.white),
        scaffoldBackgroundColor: stone,
        appBarTheme: const AppBarTheme(backgroundColor: cedar, foregroundColor: Colors.white),
        filledButtonTheme: FilledButtonThemeData(
          style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(48), backgroundColor: cedar),
        ),
        inputDecorationTheme: const InputDecorationTheme(border: OutlineInputBorder(), filled: true, fillColor: Colors.white),
        useMaterial3: true,
      ),
      home: const StartGate(),
    );
  }
}

/// يقرر الشاشة الأولى حسب دور المستخدم المسجل
class StartGate extends StatefulWidget {
  const StartGate({super.key});
  @override
  State<StartGate> createState() => _StartGateState();
}

class _StartGateState extends State<StartGate> {
  String? role;
  bool loading = true;

  @override
  void initState() {
    super.initState();
    _check();
  }

  Future<void> _check() async {
    if (Api.loggedIn) {
      try {
        final me = await Api.get('/auth/me/');
        role = me['role'];
      } catch (_) {
        await Api.logout();
      }
    }
    if (mounted) setState(() => loading = false);
  }

  @override
  Widget build(BuildContext context) {
    if (loading) return const Scaffold(body: Center(child: CircularProgressIndicator()));
    void onLogin(String r) => setState(() => role = r);
    Future<void> onLogout() async {
      await Api.logout();
      setState(() => role = null);
    }

    switch (role) {
      case 'guest':
        return GuestHome(onLogout: onLogout);
      case 'worker':
      case 'admin':
        return WorkerHome(onLogout: onLogout);
      default:
        return LoginScreen(onLogin: onLogin);
    }
  }
}
