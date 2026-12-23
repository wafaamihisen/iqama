import 'package:flutter/material.dart';

import '../api.dart';

class LoginScreen extends StatefulWidget {
  final void Function(String role) onLogin;
  const LoginScreen({super.key, required this.onLogin});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final user = TextEditingController();
  final pass = TextEditingController();
  String? error;
  bool busy = false;

  Future<void> submit() async {
    setState(() {
      busy = true;
      error = null;
    });
    try {
      final me = await Api.login(user.text.trim(), pass.text);
      if (me['role'] == 'owner') {
        await Api.logout();
        throw ApiException('حساب المالك يعمل من لوحة التحكم على الموقع.');
      }
      widget.onLogin(me['role']);
    } catch (e) {
      setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            const SizedBox(height: 48),
            Text('إقامة', style: Theme.of(context).textTheme.displaySmall?.copyWith(color: Theme.of(context).colorScheme.primary, fontWeight: FontWeight.w700)),
            const SizedBox(height: 8),
            const Text('حجوزاتك وتعليمات الدخول للضيوف، ومهام اليوم للعاملين.'),
            const SizedBox(height: 32),
            if (error != null)
              Padding(
                padding: const EdgeInsets.only(bottom: 16),
                child: Text(error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
              ),
            TextField(controller: user, decoration: const InputDecoration(labelText: 'اسم المستخدم'), textInputAction: TextInputAction.next),
            const SizedBox(height: 12),
            TextField(controller: pass, decoration: const InputDecoration(labelText: 'كلمة المرور'), obscureText: true, onSubmitted: (_) => submit()),
            const SizedBox(height: 24),
            FilledButton(onPressed: busy ? null : submit, child: Text(busy ? 'جارٍ الدخول...' : 'دخول')),
          ],
        ),
      ),
    );
  }
}
