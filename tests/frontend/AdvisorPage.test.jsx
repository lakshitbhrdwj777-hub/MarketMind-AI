import React from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { AdvisorPage } from '../../frontend/src/pages/AdvisorPage';

const { mockApi, mockAddToast } = vi.hoisted(() => ({
  mockApi: {
    getAgentStatus: vi.fn(),
    advisorChat: vi.fn(),
    runAgent: vi.fn(),
    runAllAgents: vi.fn(),
  },
  mockAddToast: vi.fn(),
}));

vi.mock('../../frontend/src/services/api', () => ({ api: mockApi }));
vi.mock('../../frontend/src/context/ToastContext', () => ({
  useToast: () => ({ addToast: mockAddToast }),
}));

describe('AI Market Advisor chat', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockApi.getAgentStatus.mockResolvedValue({
      gemini_configured: true,
      gemini_model: 'gemini-3.5-flash-lite',
      agents: [],
    });
  });

  it('renders API responses and sends the previous conversation as history', async () => {
    const user = userEvent.setup();
    mockApi.advisorChat
      .mockResolvedValueOnce({
        answer: 'Actual Gemini response one.',
        execution_mode: 'gemini_live',
        supporting_points: [],
        data_warnings: [],
      })
      .mockResolvedValueOnce({
        answer: 'Actual Gemini response two.',
        execution_mode: 'gemini_live',
        supporting_points: [],
        data_warnings: [],
      });
    render(<AdvisorPage />);

    const input = screen.getByRole('textbox', { name: 'Ask AI Market Advisor' });
    await user.type(input, 'Explain pricing intelligence.');
    await user.click(screen.getByRole('button', { name: 'Send' }));
    expect(await screen.findByText('Actual Gemini response one.')).toBeInTheDocument();

    await user.type(input, 'How does that help identify opportunities?');
    await user.click(screen.getByRole('button', { name: 'Send' }));
    expect(await screen.findByText('Actual Gemini response two.')).toBeInTheDocument();

    await waitFor(() => {
      expect(mockApi.advisorChat).toHaveBeenNthCalledWith(2, 'How does that help identify opportunities?', [
        { role: 'user', content: 'Explain pricing intelligence.' },
        { role: 'assistant', content: 'Actual Gemini response one.' },
      ]);
    });
  });

  it('shows API errors in the conversation', async () => {
    const user = userEvent.setup();
    mockApi.advisorChat.mockRejectedValueOnce(new Error('Gemini is temporarily unavailable.'));
    render(<AdvisorPage />);

    await user.type(
      screen.getByRole('textbox', { name: 'Ask AI Market Advisor' }),
      'Explain product gaps.',
    );
    await user.click(screen.getByRole('button', { name: 'Send' }));

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Gemini is temporarily unavailable.',
    );
  });
});
