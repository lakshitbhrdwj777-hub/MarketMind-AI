import React from 'react';
import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { LoginPage } from '../../frontend/src/pages/LoginPage';
import { AuthProvider } from '../../frontend/src/context/AuthContext';
import { ToastProvider } from '../../frontend/src/context/ToastContext';

function renderLogin() {
  return render(
    <ToastProvider>
      <AuthProvider>
        <LoginPage />
      </AuthProvider>
    </ToastProvider>
  );
}

describe('LoginPage Validation & Mode Switch', () => {
  it('validates invalid email and short password', async () => {
    renderLogin();
    fireEvent.change(screen.getByLabelText(/work email/i), { target: { value: 'bad-email' } });
    fireEvent.change(screen.getByLabelText(/password/i), { target: { value: '123' } });
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));
    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(/valid email/i);
    });
  });

  it('switches to Create Account mode and shows Full Name field', () => {
    renderLogin();
    fireEvent.click(screen.getByRole('tab', { name: /create account/i }));
    expect(screen.getByLabelText(/full name/i)).toBeInTheDocument();
  });
});
