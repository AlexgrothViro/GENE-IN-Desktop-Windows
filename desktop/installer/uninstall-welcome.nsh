!macro customUnWelcomePage
  Var GeneInUninstallWelcomeText

  Function un.SetGeneInUninstallWelcomeText
    ${If} $LANGUAGE == 1046 ; Portuguese (Brazil)
    ${OrIf} $LANGUAGE == 2070 ; Portuguese (Portugal)
      StrCpy $GeneInUninstallWelcomeText "O Gene-In Desktop e seus atalhos serão removidos. Seus dados locais e o ambiente Gene-In no WSL serão mantidos.$\r$\n$\r$\nFeche o Gene-In Desktop antes de continuar. Clique em Próximo para iniciar a desinstalação ou em Cancelar para sair."
    ${Else}
      StrCpy $GeneInUninstallWelcomeText "Gene-In Desktop and its shortcuts will be removed. Your local data and the Gene-In environment in WSL will be kept.$\r$\n$\r$\nClose Gene-In Desktop before continuing. Click Next to start uninstalling or Cancel to exit."
    ${EndIf}
  FunctionEnd

  !define MUI_PAGE_CUSTOMFUNCTION_PRE un.SetGeneInUninstallWelcomeText
  !define MUI_WELCOMEPAGE_TEXT "$GeneInUninstallWelcomeText"
  !insertmacro MUI_UNPAGE_WELCOME
!macroend
