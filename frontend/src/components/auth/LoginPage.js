import React, { useState } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Sparkles, Mail, Lock, User } from 'lucide-react';
import { toast } from 'sonner';

const LoginPage = () => {
  const { login, register } = useAuth();
  const [isLogin, setIsLogin] = useState(true);
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    email: '',
    password: ''
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      let result;
      if (isLogin) {
        result = await login(formData.email, formData.password);
      } else {
        if (!formData.name) {
          toast.error('Name is required');
          setLoading(false);
          return;
        }
        result = await register(formData.name, formData.email, formData.password);
      }

      if (result.success) {
        toast.success(isLogin ? 'Login successful!' : 'Registration successful!');
      } else {
        toast.error(result.error || 'Authentication failed');
      }
    } catch (error) {
      toast.error('An error occurred');
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value
    });
  };

  return (
    <div className="auth-container">
      <div className="auth-hero">
        <div className="auth-hero-content">
          <div className="auth-icon">
            <Sparkles size={64} />
          </div>
          <h1 className="auth-title">AI Data Science Assistant</h1>
          <p className="auth-subtitle">
            Autonomous agent that analyzes data, runs code, and generates insights
          </p>
        </div>
      </div>

      <div className="auth-form-container">
        <Card className="auth-card">
          <CardHeader>
            <CardTitle data-testid="auth-title">
              {isLogin ? 'Welcome Back' : 'Create Account'}
            </CardTitle>
            <CardDescription>
              {isLogin
                ? 'Sign in to access your AI data science assistant'
                : 'Get started with AI-powered data analysis'}
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="auth-form">
              {!isLogin && (
                <div className="form-field">
                  <Label htmlFor="name">Name</Label>
                  <div className="input-with-icon">
                    <User size={18} className="input-icon" />
                    <Input
                      id="name"
                      name="name"
                      type="text"
                      placeholder="John Doe"
                      value={formData.name}
                      onChange={handleChange}
                      required={!isLogin}
                      data-testid="input-name"
                      className="input-with-padding"
                    />
                  </div>
                </div>
              )}

              <div className="form-field">
                <Label htmlFor="email">Email</Label>
                <div className="input-with-icon">
                  <Mail size={18} className="input-icon" />
                  <Input
                    id="email"
                    name="email"
                    type="email"
                    placeholder="you@example.com"
                    value={formData.email}
                    onChange={handleChange}
                    required
                    data-testid="input-email"
                    className="input-with-padding"
                  />
                </div>
              </div>

              <div className="form-field">
                <Label htmlFor="password">Password</Label>
                <div className="input-with-icon">
                  <Lock size={18} className="input-icon" />
                  <Input
                    id="password"
                    name="password"
                    type="password"
                    placeholder="••••••••"
                    value={formData.password}
                    onChange={handleChange}
                    required
                    data-testid="input-password"
                    className="input-with-padding"
                  />
                </div>
              </div>

              <Button
                type="submit"
                className="auth-submit-btn"
                disabled={loading}
                data-testid="btn-submit"
              >
                {loading ? 'Please wait...' : isLogin ? 'Sign In' : 'Create Account'}
              </Button>

              <div className="auth-switch">
                <p>
                  {isLogin ? "Don't have an account?" : 'Already have an account?'}
                  <button
                    type="button"
                    onClick={() => setIsLogin(!isLogin)}
                    className="auth-switch-btn"
                    data-testid="btn-switch-auth"
                  >
                    {isLogin ? 'Sign Up' : 'Sign In'}
                  </button>
                </p>
              </div>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default LoginPage;
