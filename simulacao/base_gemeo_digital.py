"""
PEMAP - Framework Base para Gêmeo Digital
==========================================

Módulo core que fornece a infraestrutura para simulações Morpheus e Vivarium.
Implementa:
- Carregamento de configurações (YAML)
- Classe base para modelos biológicos
- Gerenciamento de estado e evolução temporal
- Logging e persistência de dados

Autor: PEMAP Team
Data: 2026-04-27
"""

import os
import yaml
import numpy as np
import pandas as pd
from abc import ABC, abstractmethod
from typing import Dict, Tuple, List, Any
from pathlib import Path
import json
from datetime import datetime


class ConfiguradorGemeoDigital:
    """Carregador central de configurações para o Gêmeo Digital."""
    
    def __init__(self, caminho_config: str = None):
        """
        Inicializa o configurador.
        
        Args:
            caminho_config: Caminho para arquivo de configuração YAML.
                           Se None, usa o padrão.
        """
        if caminho_config is None:
            # Localiza automaticamente o arquivo de config
            base_dir = Path(__file__).parent.parent
            caminho_config = base_dir / "config" / "parametros_gemeo_digital.yaml"
        
        self.caminho_config = Path(caminho_config)
        self.config = self._carregar_yaml()
        self.timestamp = datetime.now().isoformat()
        
    def _carregar_yaml(self) -> Dict:
        """Carrega arquivo YAML de configuração."""
        if not self.caminho_config.exists():
            raise FileNotFoundError(f"Arquivo de config não encontrado: {self.caminho_config}")
        
        with open(self.caminho_config, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        return config
    
    def obter(self, chave: str, padrao: Any = None) -> Any:
        """Acesso aninhado seguro a configurações (ex: 'morpheus.rigidez.rigidez_basal_kpa')."""
        chaves = chave.split('.')
        valor = self.config
        
        for c in chaves:
            if isinstance(valor, dict):
                valor = valor.get(c, padrao)
            else:
                return padrao
        
        return valor
    
    def validar_config(self) -> bool:
        """Valida se as configurações obrigatórias estão presentes."""
        secoes_obrigatorias = ['morpheus', 'vivarium', 'simulacao']
        
        for secao in secoes_obrigatorias:
            if secao not in self.config:
                raise ValueError(f"Seção obrigatória ausente: {secao}")
        
        return True


class OsciladorBiologicoBase(ABC):
    """
    Classe abstrata para modelos biológicos acoplados.
    
    Implementa interface comum para Morpheus e Vivarium:
    - Inicialização de estado
    - Evolução temporal (RK45 ou Euler)
    - Logging científico
    """
    
    def __init__(self, config: ConfiguradorGemeoDigital, nome_modelo: str):
        """
        Args:
            config: Objeto ConfiguradorGemeoDigital
            nome_modelo: Identificador do modelo (ex: 'Morpheus', 'Vivarium')
        """
        self.config = config
        self.nome_modelo = nome_modelo
        
        # Estado do modelo
        self.estado = None              # Array de estado
        self.tempo = 0.0                # Tempo simulado (horas)
        self.dt = config.obter('simulacao.time_step_h', 0.1)
        
        # Histórico
        self.historico_tempo = [self.tempo]
        self.historico_estado = []
        
        # Logging
        self.verbose = config.obter('simulacao.verbose', False)
        self.seed = config.obter('simulacao.seed_random', 42)
        np.random.seed(self.seed)
        
    @abstractmethod
    def inicializar_estado(self):
        """Inicializa vetor de estado específico do modelo. Deve ser implementado."""
        pass
    
    @abstractmethod
    def calcular_derivadas(self, estado: np.ndarray, tempo: float) -> np.ndarray:
        """
        Calcula dy/dt dado estado y e tempo t.
        
        Args:
            estado: Vetor de estado atual
            tempo: Tempo simulado
        
        Returns:
            Vetor de derivadas dy/dt
        """
        pass
    
    def evolucionar_rk45(self, n_passos: int = 1):
        """
        Evolui sistema usando Runge-Kutta 45 (adaptativo).
        
        Args:
            n_passos: Número de passos de integração
        """
        for _ in range(n_passos):
            # RK45 simplificado (sem adaptatividade, para clareza)
            k1 = self.calcular_derivadas(self.estado, self.tempo)
            k2 = self.calcular_derivadas(self.estado + 0.5*self.dt*k1, self.tempo + 0.5*self.dt)
            k3 = self.calcular_derivadas(self.estado + 0.5*self.dt*k2, self.tempo + 0.5*self.dt)
            k4 = self.calcular_derivadas(self.estado + self.dt*k3, self.tempo + self.dt)
            
            # Atualizar estado
            self.estado = self.estado + (self.dt/6.0) * (k1 + 2*k2 + 2*k3 + k4)
            self.tempo += self.dt
            
            # Log
            self.historico_tempo.append(self.tempo)
            self.historico_estado.append(self.estado.copy())
            
            if self.verbose and len(self.historico_tempo) % 100 == 0:
                print(f"[{self.nome_modelo}] t={self.tempo:.1f}h | NORM(y)={np.linalg.norm(self.estado):.3e}")
    
    def evolucionar_euler(self, n_passos: int = 1):
        """Evolui sistema usando Euler explícito (simples, menos preciso)."""
        for _ in range(n_passos):
            dy = self.calcular_derivadas(self.estado, self.tempo)
            self.estado = self.estado + self.dt * dy
            self.tempo += self.dt
            
            self.historico_tempo.append(self.tempo)
            self.historico_estado.append(self.estado.copy())
    
    def simular_ate_tempo(self, tempo_final: float, metodo: str = 'rk45'):
        """
        Simula até tempo especificado.
        
        Args:
            tempo_final: Tempo final da simulação (horas)
            metodo: 'rk45' ou 'euler'
        """
        self.inicializar_estado()
        n_passos = int((tempo_final - self.tempo) / self.dt)
        
        if metodo == 'rk45':
            self.evolucionar_rk45(n_passos)
        elif metodo == 'euler':
            self.evolucionar_euler(n_passos)
        else:
            raise ValueError(f"Método desconhecido: {metodo}")
    
    def obter_historico_dataframe(self) -> pd.DataFrame:
        """Retorna histórico como DataFrame pandas."""
        historico_array = np.array(self.historico_estado)
        
        df = pd.DataFrame(
            historico_array,
            columns=[f'y_{i}' for i in range(historico_array.shape[1])]
        )
        df.insert(0, 'tempo_h', self.historico_tempo)
        
        return df
    
    def salvar_historico(self, caminho_saida: str = None):
        """Salva histórico em CSV e HDF5."""
        if caminho_saida is None:
            caminho_saida = self.config.obter('simulacao.diretorio_saida', './dados/processados')
        
        Path(caminho_saida).mkdir(parents=True, exist_ok=True)
        
        df = self.obter_historico_dataframe()
        
        # CSV
        arquivo_csv = os.path.join(caminho_saida, f'{self.nome_modelo}_historico.csv')
        df.to_csv(arquivo_csv, index=False)
        
        # HDF5
        arquivo_h5 = os.path.join(caminho_saida, f'{self.nome_modelo}_historico.h5')
        df.to_hdf(arquivo_h5, key='historico', mode='w')
        
        print(f"✓ Histórico salvo em {arquivo_csv}")
        print(f"✓ Histórico salvo em {arquivo_h5}")
        
        return arquivo_csv, arquivo_h5


class VisualizadorResultados:
    """Utilitário para plotar resultados de simulações."""
    
    @staticmethod
    def plotar_variavel(modelo: OsciladorBiologicoBase, indice_y: int, titulo: str = None):
        """Plota evolução temporal de uma variável de estado."""
        try:
            import matplotlib.pyplot as plt
        except ImportError:
            print("Matplotlib não instalado. Pulando visualização.")
            return
        
        fig, ax = plt.subplots(figsize=(12, 6))
        historico = np.array(modelo.historico_estado)
        
        ax.plot(modelo.historico_tempo, historico[:, indice_y], linewidth=2, label=f'y[{indice_y}]')
        ax.set_xlabel('Tempo (horas)')
        ax.set_ylabel('Valor')
        ax.set_title(titulo or f'Evolução de y[{indice_y}] - {modelo.nome_modelo}')
        ax.grid(True, alpha=0.3)
        ax.legend()
        
        return fig, ax


def carregar_config_sistema() -> ConfiguradorGemeoDigital:
    """Função conveniência para carregar configuração do sistema."""
    return ConfiguradorGemeoDigital()
